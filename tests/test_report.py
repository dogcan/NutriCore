import pytest
from app.services.examples import circumference_report, show_menu, main
from app.models.patient import Patient
from app.engine.circumferences import Circumferences

P = Patient(age=45, gender="male", height_cm=175, weight_kg=95)


@pytest.mark.parametrize("number, expected", [
    ("5", "Tablo 2"), ("6", "Tablo A1"), ("7", "1.9.14")
])
def test_menu(number, expected, monkeypatch, capsys):
    choices = iter([number, "0"])
    monkeypatch.setattr("builtins.input", lambda _: next(choices))
    show_menu(P)
    assert expected in capsys.readouterr().out


def test_missing_hip():
    report = circumference_report(P, Circumferences(waist_cm=103), applicable=True)
    assert "Kalça ölçümü eksik" in report
    assert "0,589" in report


def test_missing_waist():
    report = circumference_report(P, Circumferences(hip_cm=107), applicable=True)
    assert "Bel ölçümü eksik" in report


def test_default_skip():
    assert "yorumlanmadı" in circumference_report(P, Circumferences(waist_cm=103))


def test_demo(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "0")
    main()
    report = capsys.readouterr().out
    assert "0,963" in report and "0,589" in report
    assert "22 kaynak, 12 kural" in report
