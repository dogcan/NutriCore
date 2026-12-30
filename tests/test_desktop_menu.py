from copy import deepcopy
from fractions import Fraction
import json
import shutil

import pytest

from app.database import catalog, clients, portions, recipes, usda
from app.services.case_view import example
from app.services.desktop import respond


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    root = tmp_path_factory.mktemp("desktop_menu")
    usda.import_usda(root)
    portions.ingest(root)
    with catalog.catalog(root) as db:
        recipes.setup(db)
        recipes.save(db, recipes.soup(db))
    return root / "foods.sqlite3"


@pytest.fixture
def data(source, tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    shutil.copyfile(source, tmp_path / "foods.sqlite3")
    options = respond({"action": "menu_options"})
    meals, slots = [], []
    for name, at in (("Kahvaltı", "08:00"), ("Öğle", "12:30"), ("Akşam", "19:00")):
        meals.append(dict(name=name, at=at, lines=[]))
        slots.append(dict(kind=name, choices=[r["key"] for g in options[name] for r in g]))
    targets = {code: dict(low=lo, high=hi, required=False) for code, lo, hi in (
        ("energy", "1750", ""), ("protein", "80", "90"), ("carb_total", "220", "225"), ("fat", "55", "60"))}
    return dict(action="menu_preview", date="2026-12-30", meals=meals,
                scenario=dict(reviewed=True, slots=slots, targets=targets))


def apply(data, result, **patch):
    return respond({**data, "action": "menu_apply", "confirmed": True, "token": result["token"],
                    "index": 0, **patch})


def test_generate_recheck_and_editor_roundtrip_check_raw_amounts(data, tmp_path):
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    result = respond(data)
    assert result == respond(json.loads(json.dumps(data, sort_keys=True)))
    assert (result["checked"], result["distinct"], len(result["candidates"])) == (1536, 12, 3)
    assert [c["totals"][0]["value"] for c in result["candidates"]] == ["1746.82", "1745.82", "1743.82"]
    with catalog.read_catalog() as db:
        for i, candidate in enumerate(result["candidates"]):
            meals = apply(data, result, index=i, totals=[], candidates=[])["meals"]
            assert meals == candidate["meals"]
            day = respond(dict(action="plan", meals=meals))
            amounts = {row["code"]: row["value"] for row in day["nutrients"]}
            for total in candidate["totals"]:
                expected = Fraction(0)
                for meal in meals:
                    for line in meal["lines"]:
                        amount, = db.execute("""SELECT n.amount FROM food_nutrients n
                            JOIN foods f ON f.id=n.food_id WHERE f.external_id=? AND n.nutrient_code=?""",
                            (line["fdc"], total["code"])).fetchone()
                        expected += Fraction(str(amount)) * Fraction(line["grams"]) / 100
                assert Fraction(total["value"]) == Fraction(amounts[total["code"]]) == expected
    assert list(tmp_path.iterdir()) == [path] and path.read_bytes() == before


def test_confirm_requires_exact_inputs_and_checks_even_unselected_food(data):
    result = respond(data)
    for fields in (dict(confirmed=1), dict(index=True), dict(index=-1), dict(index=3),
                   dict(token=""), dict(date="2026-12-31")):
        assert "error" in apply(data, result, **fields)
    changed = deepcopy(data)
    changed["scenario"]["targets"]["energy"]["low"] = "1750,01"
    assert "değişti" in apply(changed, result)["error"]
    with catalog.catalog() as db:
        # None of the three displayed days uses chicken, but it was eligible.
        db.execute("""UPDATE foods SET name='Changed' WHERE external_id='171477'""")
    assert "değişti" in apply(data, result)["error"]


def test_lock_keeps_recipe_and_explains_conflict(data):
    data["meals"][1]["lines"] = [dict(recipe=1, revision=1, grams="275,00")]
    data["scenario"]["slots"][1] = dict(kind="locked")
    result = respond(data)
    assert result["checked"] == 8 * 24
    meals = apply(data, result)["meals"]
    assert meals[1]["locked"] and meals[1]["lines"][0]["recipe"] == 1
    assert meals[1]["lines"][0]["grams"] == "275,00"
    assert "nutrients" in respond(dict(action="plan", meals=meals))
    limit = data["scenario"]["targets"]["energy"]
    limit.update(low="1", required=True)
    assert "Kilitli öğünler (2)" in respond(data)["error"]
    limit.update(low="1750", required=False)
    with catalog.catalog() as db:
        db.execute("UPDATE recipes SET revision=2 WHERE id=1")
    assert "Tarif sürümü" in apply(data, result)["error"]


def test_binding_endpoints_and_no_silent_relaxation(data):
    target = data["scenario"]["targets"]["energy"]
    target.update(low="1746,82", required=True)
    result = respond(data)
    assert result["distinct"] == 1
    assert result["candidates"][0]["totals"][0]["difference"] == "0"
    target.update(low="1746,8201")
    result = respond(data)
    assert not result["candidates"] and result["violations"] == 1536
    assert "error" in apply(data, result)
    target.update(low="1750", required=False)
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='fat'
                      AND food_id=(SELECT id FROM foods WHERE external_id='173424')""")
    result = respond(data)
    assert result["incomplete"] == 1536 and not result["candidates"]


def test_bad_inputs_and_no_catalog_creation(data, tmp_path, monkeypatch):
    empty = tmp_path / "empty"
    monkeypatch.setattr(catalog, "ROOT", empty)
    assert "Menü 23" in respond(data)["error"]
    for patch in (dict(reviewed=1), dict(slots=[]), dict(targets={}),
                  dict(slots=[{"kind":"locked"}]*3), dict(slots=[{"kind":"Öğle","choices":["x"]}]*3)):
        scenario = {**data["scenario"], **patch}
        assert "error" in respond(dict(data, scenario=scenario))
    assert not empty.exists()


@pytest.mark.windows_profile
def test_owner_change_and_separate_save_preserve_snapshot(data):
    client, case = clients.save_versioned(example())
    owner = dict(client=client, case=case)
    data.update(owner)
    initial = respond(data)
    rows = apply(data, initial)["meals"]
    assert not respond(dict(action="plan_list", **owner))
    saved = respond(dict(action="plan_save", **owner, date=data["date"], title="Örnek",
                         meals=rows, confirmed=True))
    opened = respond(dict(action="plan_open", **owner, id=saved["id"]))
    data["meals"][0] = opened["meals"][0]
    data["scenario"]["slots"][0] = dict(kind="locked")
    result = respond(data)
    locked = apply(data, result)["meals"][0]
    assert locked["lines"] == opened["meals"][0]["lines"]
    other, revision = clients.save_versioned(example())
    assert "error" in apply(data, result, client=other, case=revision)
    clients.revise(client, case, example())
    assert "sürümü değişti" in apply(data, result)["error"]


SOUP = dict(recipe=1, revision=1, low="0,5", high="1,5", step="0,5", unit="porsiyon")
PEAR = dict(fdc="169118", low="100", unit="g")


def only_meal(data, *groups):
    data["meals"] = data["meals"][:1]
    data["scenario"]["slots"] = [dict(kind="custom", extra=list(groups))]


def energy(low="", high=""):
    return {"energy": dict(low=low, high=high)}


def test_conflicting_meal_bounds_stop_before_catalog_access(data, monkeypatch):
    def unexpected():
        pytest.fail("catalog opened despite conflicting bounds")
    monkeypatch.setattr("app.services.desktop_menu.read_catalog", unexpected)
    scenario = data["scenario"]
    scenario["targets"]["energy"].update(low="1700", high="1800", required=True)
    scenario["mealLimits"] = [energy("600"), energy("700"), energy("500,0001")]
    error = respond(data)["error"]
    assert "1800.0001 > 1800 kcal" in error and "Kahvaltı 600" in error
    scenario["mealLimits"] = [energy("", "400"), energy("", "600"), energy("", "699,9999")]
    assert "1699.9999 < 1700 kcal" in respond(data)["error"]


@pytest.mark.parametrize("bad", [None, [], [None], [{"sugar": {}}], [{"energy": {}}],
                                energy("20"), [energy("5", "4")], [energy("-1")],
                                [energy("0,00001")], [energy("NaN")], [energy("", False)]])
def test_invalid_meal_limits_are_not_silently_ignored(data, bad):
    only_meal(data, [PEAR])
    data["scenario"]["mealLimits"] = bad
    assert "error" in respond(data)


def test_binding_meal_endpoints_confirm_and_invalidate_prior_approval(data):
    only_meal(data, [dict(PEAR, low="50", high="150", step="50")])
    scenario = data["scenario"]
    # FDC 169118 contains 57 kcal/100 g. The nonbinding daily target remains 1750.
    scenario["mealLimits"] = [energy("57", "57")]
    result = respond(data)
    assert result["checked"] == 3 and result["violations"] == 2
    assert result["failures"] == {"energy:low:1": 1, "energy:high:1": 1}
    meal = apply(data, result)["meals"][0]
    assert meal["amounts"] == {"energy": "57"} and meal["lines"][0]["grams"] == "100"
    scenario["mealLimits"] = [energy("56", "58")]
    assert "değişti" in apply(data, result)["error"]
    scenario["targets"]["energy"].update(low="57", required=True)
    scenario["mealLimits"] = [energy("57", "57")]
    assert respond(data)["distinct"] == 1


def test_unbounded_meal_and_locked_values_are_scoped(data):
    data["meals"][1]["lines"] = [dict(fdc="169118", grams="100")]
    scenario = data["scenario"]
    scenario["slots"][1] = dict(kind="locked")
    scenario["targets"]["energy"].update(low="1000", high="3000", required=True)
    scenario["mealLimits"] = [energy("", "700"), energy("57", "57"), {}]
    result = respond(data)
    assert result["candidates"] and result["candidates"][0]["meals"][1]["amounts"]["energy"] == "57"
    scenario["mealLimits"][1] = energy("58")
    assert "Kilitli satırlar" in respond(data)["error"]
    scenario["mealLimits"] = [energy("1500"), {}, energy("1500")]
    assert "3057 > 3000 kcal" in respond(data)["error"]
    scenario["mealLimits"] = [energy("", "400"), {}, energy("", "500")]
    assert "957 < 1000 kcal" in respond(data)["error"]


def test_replacing_one_line_preserves_partial_lock_without_capping_meal(data):
    only_meal(data, [PEAR])
    data["meals"][0]["lines"] = [dict(fdc="169118", grams="100"), dict(fdc="171688", grams="50")]
    scenario = data["scenario"]
    scenario["slots"][0].update(kind="replace", row=1)
    scenario["mealLimits"] = [energy("114", "114")]
    scenario["targets"]["energy"].update(low="114", required=True)
    assert respond(data)["candidates"][0]["meals"][0]["amounts"] == {"energy": "114"}
    scenario["targets"]["energy"].update(required=False)
    scenario["mealLimits"] = [energy("", "56")]
    assert "57 > 56 kcal" in respond(data)["error"]


def test_range_explanation_ignores_exclusions_and_does_not_invent_zero(data):
    only_meal(data, [dict(PEAR, high="150", step="50"), dict(fdc="171688", unit="g", low="10")])
    scenario = data["scenario"]
    scenario["excluded"] = ["171688"]
    scenario["mealLimits"] = [energy("", "0")]
    result = respond(data)
    assert not result["candidates"] and result["removed"] == 1
    assert result["ranges"] == [dict(meal=1, code="energy", unit="kcal", low="57", high="85.5",
                                     sign="<=", limit="0")]
    scenario["mealLimits"] = [{}]
    scenario["targets"]["energy"].update(low="90", required=True)
    assert respond(data)["ranges"] == [dict(meal=None, code="energy", unit="kcal", low="57",
                                             high="85.5", sign=">=", limit="90")]
    with catalog.catalog() as db:
        db.execute("""DELETE FROM food_nutrients WHERE nutrient_code='energy'
                      AND food_id=(SELECT id FROM foods WHERE external_id='169118')""")
    result = respond(data)
    assert result["incomplete"] == 2 and not result["ranges"]


def test_no_false_impossibility_inside_discrete_range_and_no_change_for_empty_limits(data):
    only_meal(data, [dict(PEAR, high="150", step="50")])
    before = respond(data)
    data["scenario"]["mealLimits"] = [energy()]
    assert respond(data)["candidates"] == before["candidates"]
    data["scenario"]["mealLimits"] = [energy("60", "61")]
    result = respond(data)
    assert not result["candidates"] and not result["ranges"] and result["violations"] == 2


@pytest.mark.parametrize("code", ["protein", "carb_total", "fat"])
def test_macro_limits_use_per_meal_values_and_daily_sums(data, code):
    data["meals"] = data["meals"][:2]
    scenario = data["scenario"]
    scenario["slots"] = [dict(kind="custom", extra=[[PEAR]]) for _ in range(2)]
    with catalog.read_catalog() as db:
        amount, = db.execute("""SELECT n.amount FROM food_nutrients n JOIN foods f ON f.id=n.food_id
            WHERE f.external_id='169118' AND n.nutrient_code=?""", (code,)).fetchone()
    scenario["mealLimits"] = [{code: dict(low=str(amount), high=str(amount))}, {}]
    scenario["targets"][code].update(low="99", high="", required=True)
    result = respond(data)
    assert result["ranges"][0]["meal"] is None
    assert Fraction(result["ranges"][0]["high"]) == 2 * Fraction(str(amount))
    scenario["targets"][code].update(required=False)
    candidate = respond(data)["candidates"][0]
    assert Fraction(candidate["meals"][0]["amounts"][code]) == Fraction(str(amount))
    assert "amounts" not in candidate["meals"][1]
    scenario["mealLimits"][0][code].update(low="", high="0")
    assert respond(data)["failures"] == {f"{code}:high:1": 1}


def bread_slice():
    rows = respond(dict(action="menu_search", term="172688"))
    bread = next(r for r in rows if r.get("fdc") == "172688")
    measure = next(m for m in bread["measures"] if "91108" in m["label"])
    assert measure["grams"] == "32"
    assert (measure["provider"], measure["release"]) == usda.SOURCE
    return dict(fdc="172688", unit="measure", measure=measure, low="1")


def test_slice_boundary_and_half_slice_step_use_final_grams(data):
    # SR Legacy 172688: 252 kcal/100 g. One 91108 slice is 32 g = 80.64 kcal.
    choice = bread_slice()
    only_meal(data, [choice])
    energy = data["scenario"]["targets"]["energy"]
    energy.update(low="1", high="80,6399", required=True)
    rejected = respond(data)
    assert not rejected["candidates"] and rejected["violations"] == 1
    energy.update(high="80,64")
    choice.update(low="0,5", high="1,5", step="0,5")
    result = respond(data)
    assert result["checked"] == 3 and result["violations"] == 1
    energy.update(low="80,64")
    exact = respond(data)
    assert exact["violations"] == 2
    meal = apply(data, exact)["meals"][0]
    assert meal["measures"] == {"0": dict(choice["measure"], count="1")}
    assert meal["lines"][0]["grams"] == "32"
    assert exact["candidates"][0]["totals"][0]["value"] == "80.64"
    assert "error" in apply(data, result)


def test_measure_change_even_in_unselected_option_requires_reselection(data):
    choice = bread_slice()
    only_meal(data, [choice, PEAR])
    data["scenario"]["targets"]["energy"].update(low="1", high="60", required=True)
    before = respond(data)
    assert before["candidates"][0]["meals"][0]["lines"][0]["fdc"] == "169118"
    with catalog.catalog() as db:
        db.execute("UPDATE portions SET grams=31 WHERE label=?", (choice["measure"]["label"],))
    assert "ölçü değişti" in apply(data, before)["error"]


def test_registered_measure_must_match_food_amount_and_source(data):
    choice = bread_slice()
    for patch in (dict(fdc="169118"), dict(measure=dict(choice["measure"], grams="33")),
                  dict(measure=dict(choice["measure"], release="other")), dict(measure=None), dict(unit="g")):
        only_meal(data, [dict(choice, **patch)])
        assert "error" in respond(data)
    only_meal(data, [choice, dict(fdc="172688", low="32", unit="g")])
    assert "tekrarlı" in respond(data)["error"]


def test_local_multi_piece_measure_scales_whole_label_and_keeps_row_index(data):
    with catalog.catalog() as db:
        portions.add_local(db, portions.food(db, "169118")[0], "2 parça", "45,1234")
    pear = next(r for r in respond(dict(action="menu_search", term="169118")) if r.get("fdc") == "169118")
    measure = next(m for m in pear["measures"] if "2 parça" in m["label"])
    assert (measure["provider"], measure["release"]) == portions.LOCAL
    choice = dict(fdc="169118", unit="measure", measure=measure, low="0,25")
    only_meal(data, [choice])
    assert "dört ondalıklı" in respond(data)["error"]
    choice["low"] = "1,5"
    data["meals"][0]["lines"] = [dict(fdc="171688", grams="50"), dict(fdc="171284", grams="100")]
    data["scenario"]["slots"][0].update(kind="replace", row=1)
    result = respond(data)
    meal = apply(data, result)["meals"][0]
    assert meal["measures"] == {"1": dict(measure, count="1.5")}
    assert [line["grams"] for line in meal["lines"]] == ["50", "67.6851"]


def test_without_measures_search_still_supports_net_grams(data):
    with catalog.catalog() as db:
        db.execute("DELETE FROM portions WHERE food_id=?", (portions.food(db, "169118")[0],))
    pear = next(r for r in respond(dict(action="menu_search", term="169118")) if r.get("fdc") == "169118")
    assert pear["measures"] == []
    only_meal(data, [PEAR])
    assert respond(data)["checked"] == 1


def test_catalog_lookup_recipe_identity_and_full_yield(data):
    rows = respond(dict(action="menu_search", term="mercimek"))
    soup = next(r for r in rows if r.get("recipe") == 1)
    assert (soup["revision"], soup["servings"], soup["final"]) == (1, 6, "1650")
    assert [r["fdc"] for r in soup["ingredients"]] == ["172420", "170000", "170393", "171413", "173468", "174158"]
    assert sum(int(r["grams"]) for r in soup["ingredients"]) == 1905
    assert any(r.get("fdc") == "169118" for r in respond(dict(action="menu_search", term="169118")))
    with catalog.read_catalog() as db:
        assert db.execute("SELECT count(*) FROM foods").fetchone()[0] == 7793


def test_custom_groups_recipe_portions_and_decimal_food_range_against_raw_sql(data):
    only_meal(data, [SOUP], [dict(PEAR, low="100,25", high="100,75", step="0,25")])
    result = respond(data)
    assert (result["checked"], result["distinct"]) == (9, 1)
    meals = apply(data, result)["meals"]
    soup, pear = meals[0]["lines"]
    assert (soup["recipe"], soup["revision"], soup["grams"]) == (1, 1, "412.5")
    assert pear["fdc"] == "169118" and pear["grams"] == "100.75"
    report = respond(dict(action="plan", meals=meals))
    with catalog.read_catalog() as db:
        for total in result["candidates"][0]["totals"]:
            code = total["code"]
            batch = sum(Fraction(g)*Fraction(str(amount))/100 for g, amount in db.execute("""
                SELECT i.net_g,n.amount FROM recipe_items i JOIN food_nutrients n ON i.food_id=n.food_id
                WHERE i.recipe_id=1 AND n.nutrient_code=?""", (code,)))
            amount, = db.execute("""SELECT n.amount FROM foods f JOIN food_nutrients n ON n.food_id=f.id
                                    WHERE f.external_id='169118' AND n.nutrient_code=?""", (code,)).fetchone()
            expected = batch / 4 + Fraction("100.75") * Fraction(str(amount)) / 100
            assert Fraction(total["value"]) == expected
            assert Fraction(next(n["value"] for n in report["nutrients"] if n["code"] == code)) == expected
    with catalog.catalog() as db:
        db.execute("UPDATE recipes SET revision=2 WHERE id=1")
    assert "Tarif sürümü" in apply(data, result)["error"]


def test_fractional_yield_never_rounded_into_editor(data):
    with catalog.catalog() as db:
        db.execute("UPDATE recipes SET final_g='1000',servings=3 WHERE id=1")
    only_meal(data, [dict(SOUP, low="1", high="", step="")])
    assert "tam çevrilemiyor" in respond(data)["error"]
    only_meal(data, [dict(recipe=1, revision=1, low="333,3333", unit="g")])
    assert apply(data, respond(data))["meals"][0]["lines"][0]["grams"] == "333.3333"


@pytest.mark.parametrize("patch", [
    dict(low="0"), dict(high="80"), dict(high="101", step="0.3"), dict(high="105"),
    dict(high="100000", step="0,0001"), dict(unit="porsiyon"), dict(fdc="missing"),
    dict(recipe=1, revision=1), dict(low="100.00001"), dict(step=False),
])
def test_custom_range_and_identity_reject_invalid_choices(data, patch):
    only_meal(data, [dict(PEAR, **patch)])
    assert "error" in respond(data)


def test_extend_and_replace_preset_group_without_dropping_a_component(data):
    slot = data["scenario"]["slots"][0]
    slot["extra"] = [[PEAR]]
    assert respond(data)["checked"] == 12 * 8 * 24
    slot["choices"] = [k for k in slot["choices"] if not k.startswith("173424:")]
    assert respond(data)["checked"] == 4 * 8 * 24
    slot["extra"] = [[]]
    assert "her gruptan" in respond(data)["error"]


def test_ingredient_exclusion_and_empty_pool_are_explained(data):
    only_meal(data, [SOUP, PEAR])
    first = respond(data)
    data["scenario"]["excluded"] = ["173468", "172420"]
    result = respond(data)
    assert result["checked"] == 1 and result["removed"] == 3
    assert len(result["reasons"]) == 2
    assert any("Mercimek" in r and "FDC 173468" in r for r in result["reasons"])
    assert apply(data, result)["meals"][0]["lines"][0]["fdc"] == "169118"
    assert "değişti" in apply(data, first)["error"]
    data["scenario"]["excluded"].append("169118")
    empty = respond(data)
    assert empty["removed"] == 4 and empty["checked"] == 0 and not empty["candidates"]
    assert "error" in apply(data, empty)


def test_preference_breaks_target_ties_once_and_never_overrides_binding_goal(data):
    only_meal(data, [PEAR, SOUP])
    for target in data["scenario"]["targets"].values():
        target.update(low="0.001", high="9000")
    assert respond(data)["candidates"][0]["meals"][0]["lines"][0]["fdc"] == "169118"
    data["scenario"]["preferred"] = ["173468"]
    chosen = respond(data)["candidates"][0]
    assert chosen["matched"] == ["173468"] and chosen["meals"][0]["lines"][0]["recipe"] == 1
    data["scenario"]["targets"]["energy"].update(high="60", required=True)
    assert respond(data)["candidates"][0]["matched"] == []
    data["scenario"]["excluded"] = ["173468"]
    assert "birlikte" in respond(data)["error"]


def test_single_row_replacement_guards_other_lines_and_locked_ingredient(data):
    data["meals"][1]["lines"] = [dict(recipe=1, revision=1, grams="275,00"),
                                   dict(fdc="170457", grams="50"), dict(fdc="171284", grams="125")]
    slot = dict(kind="replace", row=1, extra=[[PEAR]])
    data["scenario"]["slots"][1] = slot
    result = respond(data)
    assert result["checked"] == 8 * 24
    meal = apply(data, result)["meals"][1]
    assert meal["changedRow"] == 1
    assert [r["grams"] for r in meal["lines"]] == ["275,00", "100", "125"]
    assert meal["lines"][1]["fdc"] == "169118"
    data["scenario"]["excluded"] = ["173468"]
    assert "Kilitli satır" in respond(data)["error"]
    for bad in (True, -1, 3):
        slot["row"] = bad
        assert "satırı" in respond(data)["error"]


def test_turkish_inspired_templates(data):
    groups = respond(dict(action="menu_options"))
    names = ("Peynirli kahvaltı", "Bakliyat ve tahıl", "Piyaz ve salata")
    data["scenario"]["slots"] = [dict(kind=name, choices=[r["key"] for g in groups[name] for r in g])
                                 for name in names]
    result = respond(data)
    assert (result["checked"], result["distinct"], result["incomplete"]) == (2048, 32, 0)
    assert [c["totals"][0]["value"] for c in result["candidates"]] == ["1584.12", "1579.12", "1578.32"]


@pytest.mark.windows_profile
def test_single_replacement_preserves_historical_recipe_across_save_and_reopen(data):
    client, case = clients.save_versioned(example())
    owner = dict(client=client, case=case)
    only_meal(data, [SOUP], [PEAR])
    data.update(owner)
    meals = apply(data, respond(data))["meals"]
    save = dict(action="plan_save", **owner, date=data["date"], title="Örnek", confirmed=True)
    original = respond(dict(save, meals=meals))
    assert original["meals"][0]["lines"][0]["grams"] == "412.5"
    with catalog.catalog() as db:
        db.execute("UPDATE recipes SET revision=2,final_g='1200' WHERE id=1")
    data["meals"] = original["meals"]
    data["scenario"]["slots"] = [dict(kind="replace", row=1, extra=[[dict(fdc="171688", low="75", unit="g")]])]
    result = respond(data)
    changed = apply(data, result)["meals"]
    assert changed[0]["lines"][0] == original["meals"][0]["lines"][0]
    assert changed[0]["lines"][1]["fdc"] == "171688"
    updated = respond(dict(save, meals=changed))
    reopened = respond(dict(action="plan_open", **owner, id=updated["id"]))
    assert reopened["meals"][0]["lines"][0]["snapshot"]["recipeRevision"] == 1
    day = respond(dict(action="plan", **owner, meals=reopened["meals"]))
    for row in result["candidates"][0]["totals"]:
        assert Fraction(row["value"]) == Fraction(next(n["value"] for n in day["nutrients"] if n["code"] == row["code"]))
