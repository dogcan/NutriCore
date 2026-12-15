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


def test_count_unrounded_and_scaled():
    food = entry("10").lines[0].item
    plan = [Entry("Ara", "", (Line(food, D("50")),)) for _ in range(3)]
    result = diabetes_result(plan, analyze_day(plan), scenario())["counting"]
    assert result["tables"][0]["rows"][0][2:] == ["50", "5", "0,33"]
    assert result["daily"].endswith("1,00")


def test_count_incomplete_and_zero():
    nutrient = Nutrient("carb_total", "carb_total", "g", total([D(10), None]))
    mixed = Entry("Ara", "", (Line(Item("Tarif", D(100), (nutrient,)), D(100)),))
    plan = [entry("0"), mixed, entry(None)]
    result = diabetes_result(plan, analyze_day(plan), scenario(observations=[{}, {"estimate":"5"}, {}]))["counting"]
    foods, estimates, _ = result["tables"]
    assert foods["rows"][0][-1] == "0,00"
    assert foods["rows"][2][-2:] == ["≥10", "—"]
    assert foods["rows"][4][-2:] == ["—", "—"]
    assert estimates["rows"][1][3] == "—"
    assert result["daily"].endswith("—")


@pytest.mark.parametrize("profile", ["T1", "T2"])
def test_advanced_record(profile):
    data = dict(estimate="45,5", ratio="10", sensitivity="35", before="130", after="118", minutes="90")
    plan = [entry()]
    result = diabetes_result(plan, analyze_day(plan), scenario(profile=profile, observations=[data]))
    _, estimates, readings = result["counting"]["tables"]
    assert estimates["rows"][0][1:] == ["45,5", "50", "4,5", "10", "35"]
    assert readings["rows"][0][1:] == ["130", "118", "90", "-12"]


@pytest.mark.parametrize("data", [[], [None], [{"ratio":"0"}], [{"sensitivity":"NaN"}],
                                  [{"before":"-5"}], [{"minutes":"60"}], [{"after":"130"}],
                                  [{"after":"130", "minutes":"1.5"}], [{"estimate":"-1"}]])
def test_advanced_validation(data):
    plan = [entry()]
    with pytest.raises(ValueError):
        diabetes_result(plan, analyze_day(plan), scenario(observations=data))


def test_console_counting(capsys):
    values = iter(["2+", "40", "e", "e", "", "", "40", "", "", "110", "", ""])
    diabetes_menu(lambda *_: next(values), [entry("45")])
    output = capsys.readouterr().out
    assert "Günlük KH değişimi • 3,00" in output
    assert "110 | — | — | —" in output


def exercise(plan, records, **overrides):
    settings = {"confirmed": True, "method": "injection", "kind": "combined", "total": "40"}
    settings.update(overrides)
    data = scenario(observations=records, insulin=settings)
    return diabetes_result(plan, analyze_day(plan), data)["counting"]["exercise"]


def test_education_only_ratio_source():
    plan = [entry("45"), entry("45"), entry("45")]
    records = [{"ratio": "15"}, {"ratio": "10"}, {}]
    report = exercise(plan, records)
    assert "12,5 g KH" in report["estimate"]
    assert [r[3] for r in report["rows"]] == ["3,000", "4,500", "—"]
    other = exercise(plan, records, total="50")
    assert other["estimate"] != report["estimate"]
    assert other["rows"] == report["rows"]


def test_pump_and_glucose_separation():
    plan = [entry("25")]
    recorded = {"ratio": "12,5", "sensitivity": "40", "before": "145", "after": "155", "minutes": "90"}
    pump = exercise(plan, [recorded], method="pump", kind="rapid")
    assert pump["rows"][0][3] == "2,000"
    assert pump["rows"] == exercise(plan, [{"ratio":"12.5"}])["rows"]


@pytest.mark.parametrize("method,kind", [("pump","combined"), ("pump","long"), ("auto","rapid"),
                                         ("injection","long"), ("injection","regular"),
                                         ("injection","mixed"), ("injection","unknown")])
def test_unsupported_regimens(method, kind):
    report = exercise([entry()], [{"ratio":"10"}], method=method, kind=kind)
    assert report["rows"] == [] and not report["estimate"]
    assert report["notice"]


@pytest.mark.parametrize("overrides", [dict(confirmed=False), dict(confirmed=1), dict(total=""),
                                       dict(total="0"), dict(total="-10"), dict(total="Infinity"),
                                       dict(total="1e4"), dict(method=""), dict(kind="")])
def test_invalid_exercise(overrides):
    with pytest.raises(ValueError):
        exercise([entry()], [{}], **overrides)


def test_missing_carbs_and_inconsistent_total():
    result = exercise([entry(None), entry("0")], [{"ratio":"10"}]*2)
    assert all(row[3] == "—" for row in result["rows"])
    blocked = exercise([entry("50"), entry("50")], [{"ratio":"5"}]*2, total="20")
    assert not blocked["rows"] and not blocked["estimate"]


def test_insulin_console(capsys):
    answers = iter(["1i", "35", "e", "e", "", "pump", "rapid", "40",
                    "", "15", "", "", "", "", "e"])
    diabetes_menu(lambda *_: next(answers), [entry("45")])
    text = capsys.readouterr().out
    assert "Manuel pompa" in text and "12,5 g KH" in text
    assert "3,000" in text and "Uygulama dozu değildir" in text
