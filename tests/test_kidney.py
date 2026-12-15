from decimal import Decimal as D

import pytest

from app.clinical.kidney import CHECKS, evaluate
from app.engine.daily import Entry, analyze_day
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.services.desktop import respond
from app.services.kidney_view import kidney_menu, kidney_result


def example(**changed):
    data = dict(stage="G4", kg="70", age="45", kind="dry", sodium_ok=True)
    data.update(dict.fromkeys(CHECKS, True))
    return {**data, **changed}


def plan(sodium="2000", unit="mg", protein="56"):
    values = [("energy", "kcal", "2000"), ("protein", "g", protein), ("na", unit, sodium)]
    nutrients = tuple(Nutrient(code, code, u, total([D(v) if v is not None else None]))
                      for code, u, v in values)
    return [Entry("Ara", "", (Line(Item("Test", D(100), nutrients), D(100)),))]


@pytest.mark.parametrize("stage", ["G3a", "G3b", "G4", "G5"])
def test_no_dialysis(stage):
    result, manual, _, _ = evaluate(analyze_day(plan()), example(stage=stage, protein="60"))
    assert (result[0].target.low, result[0].target.high) == (1750, 2450)
    assert result[1].target.low == result[1].target.high == 56
    assert result[1].difference == 0
    assert manual[0].difference == -4


@pytest.mark.parametrize("stage", ["HD", "PD"])
def test_dialysis(stage):
    result, _, amount, _ = evaluate(analyze_day(plan()), example(stage=stage))
    assert (result[-1].target.low, result[-1].target.high) == (70, 84)
    assert len(result) == (1 if stage == "PD" else 2)
    assert amount is None


@pytest.mark.parametrize("amount,expected", [("1999.99999", "Sınırın altında"),
                                            ("2000", "Sınırda veya üzerinde"),
                                            ("2000.00001", "Sınırda veya üzerinde")])
def test_exclusive_sodium(amount, expected):
    assert evaluate(analyze_day(plan(amount)), example())[3] == expected


@pytest.mark.parametrize("bad", [dict(stage="G2"), dict(age=19), dict(age=121),
                                 dict(kg=0), dict(kg="NaN"), dict(kind="auto"),
                                 dict(energy="0"), dict(protein="-1"),
                                 *[{k: "yes"} for k in CHECKS]])
def test_scope(bad):
    with pytest.raises(ValueError):
        evaluate(analyze_day(plan()), example(**bad))


def test_missing_data():
    day = analyze_day(plan() + plan(None, protein=None))
    result = kidney_result(day, example())
    assert result["rows"][1]["status"] == "eksik veri"
    assert result["rows"][1]["difference"] == "—"
    assert result["rows"][2]["reference"] == "—"
    assert evaluate(analyze_day(plan(unit="g")), example())[2] is None
    assert evaluate(analyze_day(plan()), example(sodium_ok=False))[2] is None


def test_console_and_options(capsys):
    assert respond({"action":"kidney_options"})["checks"] == CHECKS
    inputs = iter(["G4", "current", "40", "60,5", "e", "e", "e", "e", "e", "", ""])
    kidney_menu(lambda *_: next(inputs), plan())
    out = capsys.readouterr().out
    assert "48,4" in out and "KDIGO" in out and "KDOQI" in out
