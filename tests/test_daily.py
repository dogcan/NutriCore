from decimal import Decimal as D

import pytest

from app.engine.daily import Entry, analyze_day, move_line
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.services.daily_view import daily_menu, report


def line(*values, code="energy", unit="kcal"):
    result = total(None if v is None else D(v) for v in values)
    return Line(Item("Test", D(100), (Nutrient(code, code, unit, result),)), D(100))


def entry(*lines):
    return Entry("Ara öğün", "09:30", lines)


def answers(*values):
    it = iter(values)
    return lambda *_: next(it)


@pytest.mark.parametrize("at", ["24:00", "9:10", "11:60", "0900", "12:30:00", "abc"])
def test_time(at):
    with pytest.raises(ValueError):
        Entry("Test", at, (line(10),))


def test_empty():
    with pytest.raises(ValueError):
        analyze_day([])
    with pytest.raises(ValueError):
        entry()
    with pytest.raises(ValueError):
        Entry(" ", "", (line(1),))


def test_day():
    day = analyze_day([entry(line(50), line(25)), entry(line(25))])
    assert day.grams == 300
    assert day.energy_shares == (75, 25)
    assert day.nutrients[0].value.complete_amount == 100


def test_partial(capsys):
    plan = [entry(line(12, None), line(None)), entry(line(3))]
    day = analyze_day(plan)
    v = day.nutrients[0].value
    assert v.amount == 15 and v.complete_amount is None and v.gaps == (1,)
    assert v.coverage == 50 and day.energy_shares is None
    report(plan)
    output = capsys.readouterr().out
    assert "≥15.0000" in output and "1/2" in output and "hesaplanmadı" in output


def test_zero_unknown_and_absent():
    for value in (0, None):
        day = analyze_day([entry(line(value))])
        assert day.energy_shares is None
        assert day.nutrients[0].value.amount == value
    day = analyze_day([entry(line(1)), entry(line(3, code="leu", unit="g"))])
    assert day.nutrients[1].value.gaps == (1,)
    assert day.energy_shares is None


def test_mismatched_units():
    with pytest.raises(ValueError):
        analyze_day([entry(line(2)), entry(line(3, unit="kJ"))])


def test_move():
    plan = [entry(line(10)), entry(line(20), line(30))]
    for source, target in [(0, 1), (1, 0)]:
        result = move_line(plan, source, target, 0)
        assert analyze_day(result).nutrients[0].value.amount == 60
        assert len(result) == (1 if source == 0 else 2)
    assert len(plan[0].lines) == 1
    with pytest.raises(ValueError):
        move_line(plan, 0, 0, 0)


def test_copy_edit_reorder_clear(capsys):
    plan, draft = [], [line(80)]
    daily_menu(answers("2", "Sabah", "08:30", "5", "1", "Akşam", "19:00",
                       "3", "2", "Akşam", "-", "4", "1", "50", "0",
                       "7", "2", "1", "8", "0"), plan, draft)
    assert plan[0].name == "Akşam" and plan[0].at == ""
    assert plan[0].lines[0].grams == 50 and plan[1].lines[0].grams == 100
    assert draft[0].grams == 100
    assert "120.0000" in capsys.readouterr().out
    daily_menu(answers("4", "0", "9", "h", "0"), plan, draft)
    assert len(plan) == 2
    daily_menu(answers("9", "e", "0"), plan, draft)
    assert not plan and draft


def test_cancel_edit():
    from app.services.case_view import Cancel
    plan = [entry(line(80))]
    it = iter(["3", "1", "Test", "-", "5", "1", "!"])
    def ask(*args):
        value = next(it)
        if value == "!":
            raise Cancel
        return value
    with pytest.raises(Cancel):
        daily_menu(ask, plan, [])
    assert plan == [entry(line(80))]
