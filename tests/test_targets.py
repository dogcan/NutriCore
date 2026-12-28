from decimal import Decimal as D

import pytest

from app.clinical.assessment import Preferences
from app.clinical.energy_choice import Context
from app.clinical.targets import case_targets
from app.engine.daily import Entry, analyze_day
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.engine.targets import Target, compare
from app.services.case_view import example
from app.services.target_view import target_menu, parse_target

PREF = Preferences(context=Context(setting="general", nutrition_risk="no"))


def entry(name, *values):
    data = total(None if x is None else D(x) for x in values)
    n = Nutrient("protein", "Protein", "g", data)
    return Entry(name, "", (Line(Item("Test", D(100), (n,)), D(100)),))


@pytest.mark.parametrize("values,low,high,status,diff,pct", [
    ((None,), 40, 40, "veri yok", None, None),
    ((0, None), 40, 40, "eksik veri", None, None),
    ((0,), 40, 40, "altında", "-40", "0"),
    ((0,), 0, 0, "eşit", "0", None),
    ((35,), 30, 40, "aralıkta", "0", None),
    ((42,), 30, 40, "üstünde", "2", None),
])
def test_saved_target_report(values, low, high, status, diff, pct):
    from datetime import date
    from app.models.workspace import Plan, Record
    from app.services.progress_report import plan_summary

    plan = Plan(day=date(2025, 1, 1), title="Test", entries=(entry("Test", *values),),
                targets=(Target("protein", "g", D(low), D(high)),))
    row = Record(case_id="test", content=plan)
    result, = plan_summary(row, {})["targets"]
    assert (result["status"], result["difference"], result["percent"]) == (status, diff, pct)


def answers(*values):
    it = iter(values)
    return lambda *_: next(it)


@pytest.mark.parametrize("amount,low,high,status,diff,pct", [
    (0, 80, 80, "altında", -80, 0),
    (80, 80, 80, "eşit", 0, 100),
    (100, 80, 80, "üstünde", 20, 125),
    (0, 0, 0, "eşit", 0, None),
    (20, 30, 40, "altında", -10, None),
    (30, 30, 40, "aralıkta", 0, None),
    (40, 30, 40, "aralıkta", 0, None),
    (42, 30, 40, "üstünde", 2, None),
])
def test_bounds(amount, low, high, status, diff, pct):
    day = analyze_day([entry("Test", amount)])
    row, = compare(day, [Target("protein", "g", D(low), D(high))])
    assert (row.status, row.difference, row.percent) == (status, diff, pct)


@pytest.mark.parametrize("values", [(None,), (0, None), (100, None)])
def test_missing(values):
    day = analyze_day([entry("Eksik", *values)])
    row, = compare(day, [Target("protein", "g", D(40), D(40))])
    assert row.status in ("eksik veri", "veri yok")
    assert row.percent is None and row.difference is None
    assert row.nutrient.value.gaps == (1,)


@pytest.mark.parametrize("text", ["", "-1", "NaN", "inf", "2 1", "1 2 3", "5mg", "1e6"])
def test_invalid(text):
    with pytest.raises(ValueError):
        parse_target(analyze_day([entry("A", 1)]).nutrients[0], text)


def test_precision_and_units():
    day = analyze_day([entry("A", "10.000001")])
    n = day.nutrients[0]
    target = parse_target(n, "10,0")
    row, = compare(day, [target])
    assert row.difference == D("0.000001") and row.status == "üstünde"
    for targets in ([], [target, target], [Target("protein", "mg", D(1), D(1))],
                    [Target("water", "g", D(1), D(1))]):
        with pytest.raises(ValueError):
            compare(day, targets)


def test_current_case_goals():
    targets = case_targets(example(), PREF, stress=None)
    assert [x.code for x in targets] == ["energy", "carb_total", "protein", "fat"]
    assert targets[0].low == D("1969.65")
    assert targets[2].low == D("1969.65") * 17 / 400
    assert case_targets(example().correct(weight_kg=90), PREF, stress=None)[0].low == D("1915.65")


@pytest.mark.parametrize("pref,stress", [(None, None), (PREF, object()), (Preferences(), None),
    (Preferences(context=PREF.context, protein=("1.4", "2")), None),
    (Preferences(context=PREF.context, protein=("0.95", "1.2")), None)])
def test_clinical_guards(pref, stress):
    with pytest.raises(ValueError):
        case_targets(example(), pref, stress=stress)


def test_confirmation_and_empty(capsys):
    target_menu(answers(), [], None, None, None)
    assert "Menü 34" in capsys.readouterr().out
    target_menu(answers("1", "h"), [entry("A", 1)], example(), PREF, None)
    assert "Oran %" not in capsys.readouterr().out


def test_manual(capsys):
    target_menu(answers("2", "protein", "90", "protein", "30,5 40", ""),
                [entry("A", 20), entry("B", 10, None)], None, None, None)
    out = capsys.readouterr().out
    assert "≥30.0000" in out and "30.5–40" in out and "2. B" in out
    assert "altında" not in out
