from dataclasses import replace
from decimal import Decimal as D
from itertools import permutations, product

import pytest

from app.engine.menu_search import Rule
from app.engine.nutrient_totals import total
from app.services.menu_daily import simulate_day
from prototypes.daily_menu import DAY, example, main


# Hand totals for the four combinations passing the strict sodium limit.
# Columns: energy, protein, total carbohydrate, fat, sodium including outside salt.
TOTALS = {"ACE": (1700, 80, 220, 55, 1600), "ACF": (1800, 75, 230, 64, 1800),
          "ADE": (1750, 90, 225, 54, 1800), "BCE": (1750, 75, 230, 58, 1800)}
DELTAS = {"ACE": (-50, 0, 0, 0), "ACF": (50, -5, 5, 4),
          "ADE": (0, 0, 0, -1), "BCE": (0, -5, 5, 0)}


def codes(result):
    return ["".join(e.lines[0].item.fdc for e in c.entries) for c in result.sodium.menu.candidates]


def test_all_priority_orders_and_required_subsets():
    request, exercise = example()
    for order in permutations(range(4)):
        ordered = replace(request, targets=tuple(request.targets[i] for i in order))
        for flags in product((False, True), repeat=4):
            required = {t.code for t, flag in zip(request.targets, flags) if flag}
            result = simulate_day(ordered, exercise, day=DAY, required=required)
            keys = [k for k in TOTALS if all(not flags[i] or DELTAS[k][i] == 0 for i in range(4))]
            keys.sort(key=lambda k: (tuple(abs(DELTAS[k][i]) for i in order), k))
            assert codes(result) == keys[:3], (order, required)
            menu = result.sodium.menu
            assert (menu.checked, menu.incomplete, menu.violations, menu.distinct) == (
                12, 4, 8 - len(keys), len(keys))
            for k, rows, mg in zip(keys[:3], result.comparisons, result.sodium.totals_mg, strict=True):
                assert mg == TOTALS[k][-1]
                assert [r.nutrient.value.complete_amount for r in rows] == [TOTALS[k][i] for i in order]
                assert [r.difference for r in rows] == [DELTAS[k][i] for i in order]


@pytest.mark.parametrize("code", ["energy", "protein", "carb_total", "fat"])
def test_unknown_target_value_cannot_rank_as_zero(code):
    request, exercise = example()
    entry = request.slots[0][0]
    line, = entry.lines
    nutrients = tuple(replace(n, value=total([D(1), None])) if n.code == code else n
                      for n in line.item.nutrients)
    changed = replace(line, item=replace(line.item, nutrients=nutrients))
    slots = ((replace(entry, lines=(changed,)), request.slots[0][1]), *request.slots[1:])
    result = simulate_day(replace(request, slots=slots), exercise, day=DAY)
    assert codes(result) == ["BCE"]
    assert result.sodium.menu.incomplete == 8
    assert dict(result.sodium.menu.failures)[f"eksik:gün:{code}"] == 6


def test_units_total_carbohydrate_and_missing_targets():
    request, exercise = example()
    energy, protein, carb, fat = request.targets
    for targets in ((energy, protein, fat), (replace(energy, unit="kJ"), protein, carb, fat),
                    (energy, protein, replace(carb, code="carb_available"), fat)):
        with pytest.raises(ValueError, match="toplam karbonhidrat"):
            simulate_day(replace(request, targets=targets), exercise, day=DAY)
    with pytest.raises(ValueError):
        simulate_day(request, exercise, day=DAY, required={"unrecognized"})


def test_meal_rule_is_preserved_and_zero_is_valid():
    request, exercise = example()
    request = replace(request, rules=(Rule("morning", "protein", "g", ">", D(15), 1),),
                      targets=(*request.targets[:-1], replace(request.targets[-1], low=D(0), high=D(0))))
    result = simulate_day(request, exercise, day=DAY)
    assert codes(result) == ["ADE", "ACE", "ACF"]
    assert result.comparisons[0][-1].percent is None
    assert result.comparisons[0][-1].difference == 54
    assert not simulate_day(request, exercise, day=DAY, required={"fat"}).comparisons


def test_demo_shows_signed_distance_and_both_runs(capsys):
    main()
    output = capsys.readouterr().out
    assert "Fark -1 g" in output and "Fark +5 g" in output
    assert "4 farklı sonuç" in output and "2 farklı sonuç" in output
