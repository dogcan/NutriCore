from csv import DictReader
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal as D
from fractions import Fraction
from pathlib import Path

import pytest

from app.engine.menu_search import Rule
from app.engine.nutrient_totals import total
from app.engine.targets import Target
from app.services.menu_sodium import simulate
from prototypes.sodium_menu import DAY, example, main


def run(**changes):
    request, exercise = example()
    return simulate(request, replace(exercise, **changes), day=DAY)


def validation_cases():
    path = Path(__file__).resolve().parents[1] / "docs" / "menu-sodium-validation.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        cases = list(DictReader(stream, strict=True))
    assert [c["ornek"] for c in cases] == [f"HT{i:02}" for i in range(1, 17)]
    return cases


@pytest.mark.parametrize("row", validation_cases(), ids=lambda row: row["ornek"])
def test_s56_reference_decision_and_exact_amounts(row):
    # Check the frozen worksheet independently, before exercising the production path.
    salt, nutrient = row["dis_tuz_g"], row["na_mg_100g"]
    sign, limit = row["isaret"], Fraction(row["sinir_mg"])
    assert sign in ("<", "<=")
    outside = Fraction(salt) * 2000 / 5 if salt else None
    food = Fraction(nutrient) * Fraction(row["net_g"]) / 100 if nutrient else None
    amount = None if food is None or outside is None else food + outside
    for expected, value in (("dis_na_mg", outside), ("toplam_mg", amount)):
        assert value == (Fraction(row[expected]) if row[expected] else None)
    if outside is None or outside > limit or (outside == limit and sign == "<"):
        decision = "dur"
    elif amount is None:
        decision = "eksik"
    elif amount < limit or (amount == limit and sign == "<="):
        decision = "gecer"
    else:
        decision = "elenir"
    assert decision == row["karar"]

    request, exercise = example()
    entry = request.slots[0][0]
    line, = entry.lines
    sodium, = line.item.nutrients
    sodium = replace(sodium, value=total([D(nutrient) if nutrient else None]))
    line = replace(line, item=replace(line.item, nutrients=(sodium,)), quantity=D(row["net_g"]))
    request = replace(request, slots=((replace(entry, lines=(line,)),),))
    exercise = replace(exercise, extra_salt_g=salt, upper_mg=row["sinir_mg"], sign=sign)
    if decision == "dur":
        with pytest.raises(ValueError, match="standart tuz" if not salt else "tek başına"):
            simulate(request, exercise, day=DAY)
        return
    result = simulate(request, exercise, day=DAY)
    assert result.budget.outside_mg == outside
    assert result.budget.food_limit_mg == limit - outside
    assert result.menu.checked == 1
    assert result.menu.incomplete == int(decision == "eksik")
    assert result.menu.violations == int(decision == "elenir")
    assert result.totals_mg == ((amount,) if decision == "gecer" else ())
    assert len(result.menu.candidates) == int(decision == "gecer")
    if result.menu.candidates:
        assert result.menu.candidates[0].amounts == (food,)


def test_sodium_source_matches_desktop_contract_before_search(monkeypatch):
    source = "Ö" * 160
    assert run(source=f" {source} ").source == source
    monkeypatch.setattr("app.services.menu_sodium.preview", lambda *a, **kw: pytest.fail("started search"))
    for invalid in (source + "a", "satır\niçi", "a\x00b", None, 42):
        with pytest.raises(ValueError, match="1–160"):
            run(source=invalid)


def test_synthetic_day_and_external_salt(capsys):
    result = run()
    assert (result.menu.checked, result.menu.incomplete, result.menu.violations) == (12, 4, 4)
    assert result.menu.distinct == 4
    assert result.totals_mg == (1600, 1800, 1800)
    assert result.budget.food_limit_mg == 1600
    assert result.budget.outside_mg == 400
    assert dict(result.menu.failures) == {"eksik:gün:na": 4, "ht:food-na": 4}
    main()
    assert "Plan 1200 mg + dış katkı 400 mg = 1600 mg" in capsys.readouterr().out


def test_strict_and_inclusive_limits_use_the_explicit_target():
    assert run(sign="<=").menu.distinct == 7
    assert run(extra_salt_g="0").menu.distinct == 8
    assert run(extra_salt_g="1,25", upper_mg="1700").menu.distinct == 0
    assert run(extra_salt_g="1,25", upper_mg="1700", sign="<=").totals_mg == (1700,)
    assert run(extra_salt_g="1,25", upper_mg="1700,01").totals_mg == (1700,)
    assert run(upper_mg="2300").menu.distinct == 8
    assert run(extra_salt_g="5", sign="<=").menu.violations == 8


@pytest.mark.parametrize("change", [
    {"client": "other"}, {"case": "old"}, {"day": DAY - timedelta(days=1)},
    {"age": 19}, {"age": 121}, {"age": True}, {"scope": False}, {"eligible": False},
    {"matched": 1}, {"exclusions_reviewed": None}, {"outside_only": False},
    {"standard_salt": False}, {"extra_salt_g": None}, {"extra_salt_g": ""},
    {"extra_salt_g": "-1"}, {"extra_salt_g": "1.001"}, {"extra_salt_g": "5"},
    {"extra_salt_g": "5.01", "sign": "<="}, {"upper_mg": "0"}, {"upper_mg": ""},
    {"upper_mg": "NaN"}, {"source": " "}, {"approved": 1}, {"sign": ">="},
])
def test_invalid_scope_or_missing_declaration_stops_before_search(change, monkeypatch):
    monkeypatch.setattr("app.services.menu_sodium.preview", lambda _: pytest.fail("started search"))
    with pytest.raises(ValueError):
        run(**change)


def test_second_sodium_input_rejected_and_other_constraints_preserved():
    request, exercise = example()
    for extra in (dict(rules=(Rule("extra", "na", "mg", "<=", D(1900)),)),
                  dict(targets=(Target("na", "mg", D(0), D(1500)),))):
        with pytest.raises(ValueError, match="sodyum"):
            simulate(replace(request, **extra), exercise, day=DAY)
    locked = replace(request, slots=(request.slots[0][1:], *request.slots[1:]))
    assert simulate(locked, exercise, day=DAY).totals_mg == (1800,)
    missing = replace(request, rules=(Rule("need", "protein", "g", ">", D(0)),))
    result = simulate(missing, exercise, day=DAY)
    assert result.menu.incomplete == 12 and not result.totals_mg


def test_already_counted_recipe_salt_never_added_again():
    request, exercise = example()
    entry = request.slots[0][0]
    line, = entry.lines
    recipe = replace(line.item, fdc=None, recipe_id=1, recipe_revision=1,
                     ingredients=(("A", "synthetic-v1", D(100)),))
    slot = (replace(entry, lines=(replace(line, item=recipe),)),)
    request = replace(request, slots=(slot, request.slots[1][:1], request.slots[2][:1]))
    result = simulate(request, replace(exercise, extra_salt_g="0"), day=DAY)
    assert result.totals_mg == (1200,)
    assert not result.budget.outside_mg
