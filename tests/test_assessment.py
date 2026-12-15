from decimal import Decimal as D
import pytest
from app.services.assessment import Preferences, compute, assessment_menu, report
from app.services.case_view import example,run
from app.models.case import Clinical
from app.clinical.stress import review
from app.clinical.energy_choice import Context

GENERAL = Context(setting="general", nutrition_risk="no")


def interact(case,store,*answers,stress=None):
    it=iter(answers)
    assessment_menu(case,lambda _:next(it),store,stress)


@pytest.mark.parametrize("method,activity,pal,tee",[
    ("1","1",None,"2188.5"),("1","2",None,"2553.25"),
    ("2","1",None,"2334.5244"),("2","2",None,"2723.6118"),
    ("3","3","1,7","3336.998")])
def test_methods(method,activity,pal,tee):
    r,g,rows,_=compute(example(),Preferences(method,activity,pal,context=GENERAL))
    assert r.total==D(tee) and g.energy==D(tee)*D("0.9")
    assert sum(row[0] for row in rows)==g.energy.quantize(D(".01"))


@pytest.mark.parametrize("kwargs",[dict(activity="3"),dict(method="3"),dict(method="0"),
    dict(goal="4",amount="200"),dict(goal="3"),dict(profile="6"),
    dict(shares=("50","20","20")),dict(protein=("1",)),dict(protein=("2","1")),
    dict(pal="1.6")])
def test_bad(kwargs):
    with pytest.raises(ValueError):
        compute(example(),Preferences(context=GENERAL, **kwargs))


@pytest.mark.parametrize("label,limits",[
    ("Ortak protein aralığı yok",("1.4","2")),
    ("ortak aralığın dışında",("0.95","1.2")),
    ("Ortak protein aralığı 76.00",("0.8","1"))])
def test_conflict(label,limits,capsys):
    report(example(),Preferences(context=GENERAL, protein=limits))
    assert label in capsys.readouterr().out


@pytest.mark.parametrize("clinical",[Clinical(fluid="unknown"),Clinical(fluid="edema"),
    Clinical(fluid="clear",drugs="test"),Clinical(fluid="clear",diagnoses="test")])
def test_block(clinical,capsys):
    report(example().clinical_update(clinical),Preferences(context=GENERAL))
    assert "TEE " not in capsys.readouterr().out


def test_separate(capsys):
    a=example()
    b=a.revise(name="İkinci")
    store={}
    interact(a,store,"3","e","e")
    interact(b,store,"2","e","e","2","1","1","2","55 17 28","")
    assert len(store)==2
    capsys.readouterr()
    interact(a,store,"")
    assert "1969.65" in capsys.readouterr().out
    interact(b,store,"2")
    assert list(store)==[a.name.casefold()]


def test_stress(capsys):
    store={}
    interact(example(),store,"3","e","e")
    capsys.readouterr()
    interact(example(),store,stress=review("8"))
    assert not store and "TEE " not in capsys.readouterr().out


@pytest.mark.parametrize("answers",[("h",),("",),("e","h"),("e","")])
def test_no_confirmation(answers,capsys):
    store={}
    interact(example(),store,"3",*answers)
    assert not store and "TEE " not in capsys.readouterr().out


def test_recalculate(monkeypatch,capsys):
    seq=iter(["10","21","3","e","e","3","","","","90","e","21","","0","e"])
    monkeypatch.setattr("builtins.input",lambda _:next(seq))
    run()
    text=capsys.readouterr().out
    assert text.count("1969.65")==1 and "1915.65" in text and "Ölçüm yok" in text


def test_changed_bmi(capsys):
    report(example().correct(weight_kg=70),Preferences(context=GENERAL))
    out=capsys.readouterr().out
    assert "Yeniden değerlendirme" in out and "1969.65" not in out


@pytest.mark.parametrize("context", [
    None, Context(setting="general"), Context(setting="general", nutrition_risk="yes"),
    Context(setting="sport", nutrition_risk="no"),
    Context(setting="general", nutrition_risk="no", measured_ree=1500),
])
def test_compute_requires_confirmed_context(context):
    with pytest.raises(ValueError, match="uygunluğu"):
        compute(example(), Preferences(context=context))


def test_compute_rejects_stress():
    with pytest.raises(ValueError, match="stres"):
        compute(example(), Preferences(context=GENERAL), stress=review("8"))


def test_updated_nutrition_requires_confirmation(monkeypatch, capsys):
    from app.services.case_view import FOOD
    answers = iter(["10", "21", "3", "e", "e", "7", "Yeni öğün bilgisi",
                    *([""] * (len(FOOD) - 1)), "21", "", "0", "e"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    run()
    text = capsys.readouterr().out
    assert text.count("1969.65") == 1
    assert "uygunluğu yeniden doğrula" in text
