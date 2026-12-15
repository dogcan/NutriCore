from decimal import Decimal as D

import pytest

from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.engine.targets import Target
from app.services.calculations import PlanReport, body_summary, meal_report
from app.services.case_view import example


def food(protein, fat, unit="g"):
    return Item("Örnek", D(100), (
        Nutrient("protein", "Protein", "g", total([D(protein)])),
        Nutrient("fat", "Yağ", unit, total([fat])),
    ))


def entry():
    return Entry("Ara", "", (Line(food(4, None), D(50)),))


def test_meal_contributions(capsys):
    report = meal_report(iter(entry().lines))
    assert report.contributions[0][0].value.amount == 2
    assert report.per100[0].value.amount == 4
    assert report.per100[1].value.complete_amount is None
    assert capsys.readouterr().out == ""


def test_plan_isolated():
    original = [entry()]
    report = PlanReport(original)
    original.clear()
    preview = report.preview(0, 0, food(8, D(1)), "protein")
    assert report.day.grams == 50
    assert preview.plan.day.grams == 25
    protein, fat = preview.differences
    assert protein.difference == 0
    assert fat.difference is None
    assert fat.after.amount == D("0.25")
    target = Target("fat", "g", D(1), D(1))
    assert report.compare_targets([target])[0].difference is None
    assert preview.plan.compare_targets([target])[0].difference == D("-0.75")


@pytest.mark.parametrize("meal,row", [(-1, 0), (0, -1), (1, 0), (0, 1)])
def test_preview_bounds(meal, row):
    with pytest.raises(ValueError):
        PlanReport([entry()]).preview(meal, row, food(8, None), "protein")


def test_preview_other_unit():
    with pytest.raises(ValueError, match="birimi"):
        PlanReport([entry()]).preview(0, 0, food(8, D(2), "mg"), "protein")


def test_case_safeguards():
    case = example()
    assert body_summary(case).bmi > 0
    with pytest.raises(ValueError, match="21"):
        PlanReport([entry()]).compare_case(case, None, stress=None)
