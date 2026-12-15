from decimal import Decimal as D
import sqlite3

import pytest

from app.database import recipes
from app.database.batch_cards import save
from app.database.card_matches import Match, save_profile, setup
from app.database.catalog import catalog, read_catalog
from app.database.extended import extend
from app.database.meal import food_item, recipe_item
from app.database.portions import food, ingest, measures
from app.database.usda import import_usda
from app.engine.batch import standard
from app.engine.meal import Item, Line, Nutrient, analyze
from app.engine.nutrient_totals import total
from app.services.case_view import run
from app.services.meal_view import add_line, display, meal_menu


def answers(*values):
    it = iter(values)
    return lambda *_: next(it)


def item(*values, unit="g"):
    data = total(None if v is None else D(v) for v in values)
    return Item("Test", D(100), (Nutrient("protein", "Protein", unit, data),))


def amounts(*lines):
    return {n.code: n.value for n in analyze(lines).nutrients}


def test_empty():
    with pytest.raises(ValueError):
        analyze([])


@pytest.mark.parametrize("quantity", ["0", "-1", "NaN", "Infinity", "100001"])
def test_invalid_quantity(quantity):
    with pytest.raises(ValueError):
        Line(item(0), D(quantity))


def test_incompatible_units():
    with pytest.raises(ValueError, match="birimi"):
        analyze([Line(item(1), D(50)), Line(item(1, unit="mg"), D(50))])


def test_repeat_and_fraction():
    line = Line(item(10), D("12.5"))
    meal = analyze([line, line])
    assert meal.grams == 25
    value = meal.nutrients[0].value
    assert value.complete_amount == D("2.5")
    assert value.per100(meal.grams).amount == 10


def test_partial_recipe_is_not_complete(capsys):
    line = Line(item(5, None, 0), D(50))
    v = amounts(line)["protein"]
    assert v.amount == D("2.5") and v.complete_amount is None and v.gaps == (1,)
    other = Line(item(0), D(50))
    v = amounts(line, other)["protein"]
    assert v.coverage == 50 and v.amount == D("2.5")
    display([line, other], full=True)
    out = capsys.readouterr().out
    assert "≥2.5000" in out and "eksik malzeme (2,)" in out


def test_absent_and_unknown():
    missing = Line(item(None), D(10))
    assert amounts(missing)["protein"].amount is None
    fat = Item("Yağ", D(100), (Nutrient("fat", "Yağ", "g", total([D(0)])),))
    values = amounts(missing, Line(fat, D(100)))
    assert values["fat"].amount == 0 and values["fat"].gaps == (1,)
    assert values["protein"].gaps == (1, 2)


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    path = tmp_path_factory.mktemp("meal")
    import_usda(path)
    extend(path)
    ingest(path)
    with catalog(path) as db:
        recipes.setup(db)
        recipes.save(db, recipes.soup(db))
        setup(db)
        matches = [Match(f, "yaklaşık", D(60) if i == 4 else None)
                   for i, f in enumerate(["172420", "169761", "171413", "170459", "167746", "173468"])]
        save_profile(db, save(db, standard(1)), "Örnek", matches)
    return path


@pytest.fixture
def ready(root, monkeypatch):
    monkeypatch.setattr("app.database.catalog.ROOT", root)
    return root


def test_read_only(ready):
    with read_catalog() as db, pytest.raises(sqlite3.OperationalError):
        db.execute("CREATE TABLE forbidden(x)")


def test_no_implicit_setup(tmp_path, monkeypatch):
    monkeypatch.setattr("app.database.catalog.ROOT", tmp_path)
    with pytest.raises(ValueError):
        add_line("1", answers())
    assert not (tmp_path / "foods.sqlite3").exists()
    with catalog(tmp_path):
        pass
    for op in ("2", "3"):
        with pytest.raises(ValueError):
            add_line(op, answers())


def test_saved_recipe_and_egg(ready):
    with read_catalog() as db:
        egg = Line(food_item(db, "171287"), D(50))
        soup = recipe_item(db, recipes.load(db, 1))
    portion = Line(soup, D(1), "porsiyon")
    assert portion.grams == 275
    assert amounts(portion) == amounts(Line(soup, D(275)))
    rows = amounts(egg, portion)
    assert len(rows) == 81
    assert rows["energy"].amount == D("71.5") + D("953.6") / 6
    assert rows["water"].gaps == (2,)
    assert rows["carb_available"].amount is None


def test_household_measure(ready):
    with read_catalog() as db:
        options = measures(db, food(db, "171287")[0])
        idx = next(i for i, (label, _) in enumerate(options, 1) if "88374" in label)
    egg = add_line("1", answers("171287", str(idx), "1/2"))
    assert egg.grams == 25 and amounts(egg)["energy"].amount == D("35.75")


def test_mass_balance_applied_once(ready):
    line = add_line("3", answers("1", "250", "275", "3", "e", "0502", "3", "2", "1/2"))
    assert line.grams == D("137.5")
    values = amounts(line)
    assert values["energy"].amount == D("61.785")
    assert values["folate"].amount == D("32.91")
    assert values["leu"].amount is None


def test_edit_and_remove(ready, capsys):
    lines = []
    meal_menu(answers("2", "1", "2", "1", "4", "1", "0", "5", "0", "0"), lines)
    assert lines[0].grams == 275
    assert "Öğün değiştirilmedi" in capsys.readouterr().out
    meal_menu(answers("4", "1", "137,5", "7", "h", "0"), lines)
    assert lines[0].grams == D("137.5")
    meal_menu(answers("5", "1", "0"), lines)
    assert lines == []


def test_run_session(ready, monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", answers("33", "1", "171287", "0", "50",
                        "0", "33", "2", "1", "2", "1", "6", "7", "e", "0", "0"))
    run()
    out = capsys.readouterr().out
    assert "Öğün toplamı 325 g" in out and "230.4333" in out and "Satır katkıları" in out


def test_turkish_search_does_not_install_aliases(ready):
    with read_catalog() as db:
        count = db.execute("SELECT count(*) FROM aliases").fetchone()
    line = add_line("1", answers("somon", "171998", "0", "150"))
    assert line.grams == 150
    with read_catalog() as db:
        assert db.execute("SELECT count(*) FROM aliases").fetchone() == count


def test_demo(ready, capsys):
    lines = [add_line("1", answers(code, "0", grams))
             for code, grams in [("173424", "50"), ("171688", "150")]]
    lines.append(add_line("2", answers("1", "2", "1")))
    assert analyze(lines).grams == 475
    display(lines)
    output = capsys.readouterr().out
    assert "Öğün toplamı 475 g" in output
    assert "314.4333" in output and "15.1973" in output
    assert "≥165.6500" in output and amounts(*lines)["water"].gaps == (3,)
    assert amounts(*lines)["carb_available"].amount is None


def test_daily_session(ready, monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", answers(
        "33", "1", "173424", "0", "50", "0",
        "34", "2", "Kahvaltı", "08:00", "1", "Öğle", "12:30",
        "2", "1", "2", "1", "0", "0", "34", "8", "0", "0", "e"))
    run()
    output = capsys.readouterr().out
    assert "Gün toplamı • 325.00 g" in output
    assert "236.4333" in output and "Kahvaltı" in output and "Öğle" in output


def test_case_daily_comparison(ready, monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", answers(
        "10", "21", "3", "e", "e", "34", "1", "Kahvaltı", "08:00",
        "1", "173424", "0", "50", "0", "0", "35", "1", "e", "0", "e"))
    run()
    report = capsys.readouterr().out.split("35 Günlük hedef karşılaştırması")[-1]
    assert "1969.65" in report and "77.5000" in report and "-1892.15" in report
    assert "altında" in report


@pytest.mark.parametrize("values", [(None,), (0,), (2, None)])
def test_exchange_rejects_missing_partial_or_zero(values):
    from app.engine.exchange import propose
    with pytest.raises(ValueError):
        propose(Line(item(4), D(50)), item(*values), "protein")
    with pytest.raises(ValueError):
        propose(Line(item(*values), D(50)), item(4), "protein")


def test_exchange_servings_and_units():
    from dataclasses import replace
    from app.engine.exchange import propose
    line = Line(replace(item(10), servings=4), D(2), "porsiyon")
    assert propose(line, item(3), "protein").grams == D("166.67")
    with pytest.raises(ValueError):
        propose(line, item(3, unit="mg"), "protein")
    with pytest.raises(ValueError):
        propose(line, item(3))


def test_exchange_catalog(ready):
    from app.engine.exchange import PORTIONS, alternatives, propose
    with read_catalog() as db:
        foods = {key: food_item(db, key) for key in PORTIONS}
    for key, source in foods.items():
        assert alternatives(source)
        for target in alternatives(source):
            line = Line(source, D(PORTIONS[key][1]))
            assert propose(line, foods[target]).grams == PORTIONS[target][1]
    for key in ("171688", "171413"):
        with pytest.raises(ValueError):
            propose(Line(foods["171688"], D(100)), foods[key])


@pytest.mark.parametrize("confirm", ["e", "h"])
def test_exchange_confirmation(ready, capsys, confirm):
    from app.engine.daily import Entry
    from app.services.exchange_view import exchange_menu
    with read_catalog() as db:
        apple = Line(food_item(db, "171688"), D(150))
    entry = Entry("Ara", "15:00", (apple,))
    plan = [entry, entry]
    exchange_menu(answers("1", "1", "2", "1", "h", confirm), plan)
    assert "Gün toplamı" in capsys.readouterr().out
    assert plan[1] is entry
    if confirm == "e":
        assert plan[0].lines[0].item.fdc == "169118"
        assert plan[0].lines[0].grams == D(180)
    else:
        assert plan[0] is entry


def test_exchange_nutrient_menu(ready, capsys):
    from app.engine.daily import Entry
    from app.services.exchange_view import exchange_menu
    plan = [Entry("Ara", "", (Line(item(5), D(100)),))]
    exchange_menu(answers("1", "1", "1", "1", "171534", "e", "e"), plan)
    assert plan[0].lines[0].item.fdc == "171534"
    assert abs(amounts(*plan[0].lines)["protein"].amount - 5) < D("0.002")
    assert "→" in capsys.readouterr().out


def test_desktop_search_and_plan(ready):
    from app.services.desktop import respond
    apple = next(x for x in respond({"action": "search", "term": "elma"}) if x["fdc"] == "171688")
    assert "Apple" in apple["original"]
    soup = next(x for x in respond({"action": "search", "term": "mercimek"}) if "recipe" in x)
    food = {**apple, "grams": "150,0"}
    dish = {**soup, "grams": "275"}
    payload = {"action": "plan", "meals": [
        {"name": "Ara", "at": "", "lines": [food]},
        {"name": "Öğle", "at": "12:00", "lines": [dish]}]}
    result = respond(payload)
    assert len(result["meals"]) == 2
    assert sum(map(D, result["shares"])) == pytest.approx(D(100))
    energy = next(n for n in result["meals"][0] if n["code"] == "energy")
    assert D(energy["value"]) == 78
    dish["revision"] += 1
    assert "sürümü" in respond(payload)["error"]


@pytest.mark.parametrize("grams", ["0", "NaN", "1e3", "-2", "100001", "0.00001"])
def test_desktop_invalid_quantity(ready, grams):
    from app.services.desktop import respond
    meal = {"name": "Ara", "at": "", "lines": [{"fdc": "171688", "grams": grams}]}
    assert "error" in respond({"action": "plan", "meals": [meal]})


def test_desktop_missing_nutrients():
    from app.services.desktop_plan import nutrient_row
    for amounts, value in [((None,), None), ((1, None), D(1)), ((0,), D(0))]:
        result = nutrient_row(item(*amounts).nutrients[0])
        assert (D(result["value"]) if result["value"] is not None else None) == value
        assert bool(result["gaps"]) == (None in amounts)


def test_desktop_kidney(ready):
    from app.services.desktop import respond
    scenario = dict(stage="G4", kind="reference", age=50, kg="70", weight=True,
                    stable=True, scope=True, matched=True, sodium_ok=True)
    meal = {"name": "Ara", "at": "", "lines": [{"fdc": "171688", "grams": "150"}]}
    request = {"action": "kidney", "meals": [meal], "scenario": scenario}
    rows = respond(request)["rows"]
    assert rows[0]["amount"] == "78"
    assert rows[1]["reference"] == "56"
    assert rows[2]["reference"] == "< 2000"
    scenario["stable"] = False
    assert "error" in respond(request)


def test_desktop_diabetes(ready):
    from app.services.desktop import respond
    data = dict(profile="T1", age="45", matched=True, scope=True, goals=["20"])
    meal = {"name": "Ara", "at": "", "lines": [{"fdc": "171688", "grams": "150"}]}
    payload = {"action": "diabetes", "meals": [meal], "scenario": data}
    assert respond(payload)["rows"][0][1:4] == ["20,715", "20", "0,715"]
    data.update(profile="T2", energy="2000")
    assert respond(payload)["totals"][1][-1] == "-1922"
    data["matched"] = False
    assert "error" in respond(payload)


def test_desktop_review(ready):
    from app.services.desktop import respond
    meal = {"name":"Ara", "at":"", "lines":[{"fdc":"171688", "grams":"150"}]}
    for key in respond({"action":"review_options"})["profiles"]:
        data = dict(profile=key, age=40, matched=True, eligible=True, scope=True, salt="1",
                    cups="0", drinks="0", tee="2200")
        report = respond({"action":"review","scenario":data,"meals":[meal]})
        assert report["tables"][1]["rows"][0][2] == "Ara"
        if key == "ht":
            assert report["tables"][0]["rows"][1][1] == "401,5"


def test_desktop_sports(ready):
    from app.services.desktop import respond
    meal = {"name":"Ara", "at":"08:00", "lines":[{"fdc":"171688", "grams":"150"}]}
    data = dict(profile="moderate", age=30, kg="70", start="09:00", end="10:00",
                scope=True, matched=True, eligible=True)
    report = respond({"action":"sports","meals":[meal],"scenario":data})
    assert report["tables"][0]["rows"][0][1:5] == ["—", "—", "350–490", "Veri eksik"]
    assert report["tables"][1]["rows"][0][2:6] == ["60 dk önce","20,715","—","0,39"]


def test_desktop_optimization(ready):
    from app.services.desktop import respond
    meal = {"name":"Ara","at":"","lines":[{"fdc":"171688","grams":"150"}]}
    data = dict(targets={"energy":"52"}, allowed=["100"], confirmed=True)
    payload = {"action":"optimize","meals":[meal],"scenario":data}
    result = respond(payload)
    assert result["changes"][0]["grams"] == "100"
    assert meal["lines"][0]["grams"] == "150"
    assert any(row[1:4] == ["78","52","52"] for row in result["rows"])
    data["confirmed"] = False
    assert "error" in respond(payload)
