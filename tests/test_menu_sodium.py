from dataclasses import replace
from datetime import timedelta
from decimal import Decimal as D

import pytest

from app.engine.menu_search import Rule
from app.engine.targets import Target
from app.services.menu_sodium import simulate
from prototypes.sodium_menu import DAY, example, main


def run(**changes):
    request, exercise = example()
    return simulate(request, replace(exercise, **changes), day=DAY)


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
