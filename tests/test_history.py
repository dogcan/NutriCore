from datetime import date
import pytest
from pydantic import ValidationError
from app.engine.weight_history import Weight, Interval, History, review, report, months_before
from app.services.examples import main


def case(kg=95, day="2026-06-14", intent="unplanned", fluid="clear", age=45):
    previous = Weight(day=day, kg=100, fluid=fluid)
    interval = Interval(previous=previous, intent=intent)
    current = Weight(day="2026-12-14", kg=kg, fluid="clear")
    return History(age=age, current=current, previous=[interval])


@pytest.mark.parametrize("kg,day,end", [
    (95, "2026-06-14", "(%5) aşılmadı"),
    (94.9999, "2026-06-14", "(%5) aşıldı"),
    (94, "2026-06-13", "(%10) aşılmadı"),
    (90, "2026-06-13", "(%10) aşılmadı"),
    (89.99, "2026-06-13", "(%10) aşıldı"),
    (101, "2026-09-14", "net kayıp yok"),
    (100, "2026-09-14", "net kayıp yok"),
])
def test_cutoffs(kg, day, end):
    h = case(kg, day)
    assert review(h.age, h.previous[0], h.current).endswith(end)


@pytest.mark.parametrize("args", [
    {"fluid":"ascites"}, {"fluid":"unknown"}, {"fluid":"edema"},
    {"intent":"unknown"}, {"intent":"planned"}, {"age":19}
])
def test_skip(args):
    assert "eşik aşıldı" not in report(case(80, **args))
    assert "GLIM" not in report(case(80, **args))


@pytest.mark.parametrize("kg", [0, -1, "NaN", "Infinity"])
def test_bad_weight(kg):
    with pytest.raises(ValidationError):
        case(kg)


@pytest.mark.parametrize("day", ["2026-12-14", "2026-12-15", "2026-02-29"])
def test_dates(day):
    with pytest.raises(ValidationError):
        case(day=day)


def test_duplicate():
    h = case()
    with pytest.raises(ValidationError):
        History(age=45, current=h.current, previous=h.previous*2)


def test_leap():
    assert months_before(date(2024, 8, 31), 6) == date(2024, 2, 29)


def test_missing():
    assert report(History(age=45, current=case().current)).count("kayıt yok") == 5


def test_menu_8(monkeypatch, capsys):
    answers = iter(["8", "0"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    main()
    out = capsys.readouterr().out
    assert "10.1002/jpen.2756" in out and "%6.86" in out
