import pytest
from app.services.assessment import report, Preferences, compute
from app.services.case_view import example,run
from app.models.case import Clinical
from app.engine.circumferences import Circumferences
from app.clinical.stress import review
from app.clinical.energy_choice import Context

GENERAL = Context(setting="general", nutrition_risk="no")


@pytest.mark.parametrize("text",["Bel/kalça oranı 0.96","Bel/boy oranı 0.59","Ödem ve asit bildirilmedi",
    "Yağsız kütle (FFM)", "Yağ kütlesi (FM)", "0.88 g/kg/gün","1.09 g/kg/gün",
    "1.03 g/kg/gün","1.22 g/kg/gün","EKSİK BİLGİLER","Alerji bilgisi","Ölçüm cihazı"])
def test_display(text,capsys):
    report(example(),Preferences(context=GENERAL))
    out=capsys.readouterr().out
    assert text in out and "clear/edema" not in out and "85.50 kg" not in out


@pytest.mark.parametrize("status",["ascites","edema","unknown"])
def test_restricted(status,capsys):
    report(example().clinical_update(Clinical(fluid=status)),Preferences(context=GENERAL))
    out=capsys.readouterr().out
    assert "EKSİK BİLGİLER" in out and "PROTEİN KARŞILAŞTIRMASI" not in out
    assert "Bel/kalça oranı" not in out


def test_partial(capsys):
    report(example().revise(measures=Circumferences(waist_cm=103)))
    out=capsys.readouterr().out
    assert "Bel/boy oranı" in out and "Bel/kalça oranı" not in out and "Kalça ölçümü" in out


@pytest.mark.parametrize("pct,weight",[("5",90.25),("10",85.5)])
def test_independent(pct,weight):
    base=compute(example(),Preferences(context=GENERAL))
    changed=compute(example(),Preferences(context=GENERAL, weight_percent=pct))
    assert changed[1].weight==weight and changed[2]==base[2] and base[1].weight is None


def test_no_stale(capsys):
    report(example().correct(weight_kg=90),Preferences(context=GENERAL, weight_percent="10"))
    out=capsys.readouterr().out
    assert "81.00 kg" in out and "1.22 g/kg/gün" not in out and "Bel/boy oranı" not in out


def test_stress_checklist(capsys):
    report(example(),stress=review("8"))
    out=capsys.readouterr().out
    assert "EKSİK BİLGİLER" in out and "PROTEİN KARŞILAŞTIRMASI" not in out


def test_demo(monkeypatch,capsys):
    seq=iter(["10","21","4","e","e","0","e"])
    monkeypatch.setattr("builtins.input",lambda _:next(seq))
    run()
    out=capsys.readouterr().out
    assert "85.50 kg" in out and "1969.65" in out
