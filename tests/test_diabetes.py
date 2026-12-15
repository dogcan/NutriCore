from decimal import Decimal as D

import pytest

from app.clinical.diabetes import evaluate
from app.engine.daily import Entry, analyze_day
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.services.diabetes_view import diabetes_menu, diabetes_result


def entry(kh="50", energy="1000", fiber="14", unit="g"):
    raw = [("energy", "kcal", energy), ("carb_total", unit, kh), ("fiber", "g", fiber),
           ("carb_available", "g", "25"), ("protein", "g", "10"), ("fat", "g", "5")]
    nutrients = tuple(Nutrient(code, code, u, total([D(v) if v is not None else None]))
                      for code, u, v in raw)
    return Entry("Ara", "10:00", (Line(Item("Test", D(100), nutrients), D(100)),))


def scenario(**kwargs):
    data = dict(profile="T1", age="35", scope=True, matched=True)
    return {**data, **kwargs}


def test_meal_targets():
    day = analyze_day([entry(), entry("0")])
    rows, totals, *_ = evaluate(day, scenario(goals=["54,5", "0"]))
    assert rows[0] == dict(carbs=D(50), goal=D("54.5"), difference=D("-4.5"),
                           protein=D(10), fat=D(5))
    assert rows[1]["difference"] == 0
    assert totals[0][1:] == (50, None, None)


def test_daily_targets_and_distribution():
    day = analyze_day([entry(), entry("150")])
    rows, totals, *_ = evaluate(day, scenario(profile="T2", carbs="180", energy="2200"))
    assert [r["share"] for r in rows] == [25, 75]
    assert [t[3] for t in totals] == [20, -200]


@pytest.mark.parametrize("fiber,meets", [("13.999999", False), ("14", True), ("15", True), (None, None)])
def test_fiber_boundary(fiber, meets):
    assert evaluate(analyze_day([entry(fiber=fiber)]), scenario())[-1] is meets


@pytest.mark.parametrize("energy", ["0", None])
def test_zero_and_unknown(energy):
    rows, totals, _, minimum, meets = evaluate(analyze_day([entry("0", energy)]),
                                              scenario(profile="T2", carbs="0"))
    assert rows[0]["share"] is None
    assert totals[0][-1] == 0
    assert minimum is meets is None


def test_partial_day():
    plan = [entry(), entry(None, fiber=None)]
    day = analyze_day(plan)
    rows, totals, fiber, _, meets = evaluate(day, scenario(profile="T2", carbs="50"))
    assert rows[0]["carbs"] == 50
    assert all(r["share"] is None for r in rows)
    assert totals[0][-1] is fiber is meets is None
    result = diabetes_result(plan, day, scenario(goals=["50", "10"]))
    assert result["rows"][1][1:4] == ["—", "10", "—"]


@pytest.mark.parametrize("bad", [dict(age=19), dict(age=121), dict(age="20.5"), dict(scope=1),
                                 dict(matched=False), dict(profile="other"), dict(goals=[]),
                                 dict(goals=["-2"]), dict(profile="T2", energy="0"),
                                 dict(profile="T2", carbs="NaN")])
def test_bad_inputs(bad):
    with pytest.raises(ValueError):
        evaluate(analyze_day([entry()]), scenario(**bad))


def test_unit():
    with pytest.raises(ValueError):
        evaluate(analyze_day([entry(unit="mg")]), scenario())


@pytest.mark.parametrize("profile", ["1", "2"])
def test_console(profile, capsys):
    values = iter([profile, "40", "e", "e", "", ""])
    diabetes_menu(lambda *_: next(values), [entry()])
    output = capsys.readouterr().out
    assert f"Tip {profile}" in output and "ADA 2027" in output
    assert "Referansa eşit" in output
