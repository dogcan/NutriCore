from datetime import timedelta
import pytest
from app.models.case import Clinical, Nutrition, Session
from app.engine.weight_history import Weight, Interval
from app.services.case_view import example, edit
from main import main


def test_switch():
    s=Session()
    a=example()
    s.add(a)
    s.add(a.revise(name="B",nutrition=Nutrition(),composition=None,previous=()))
    assert not s.current.nutrition.dislikes and s.current.composition is None
    s.select(a.name)
    assert s.current.nutrition.dislikes=="Brokoli"


@pytest.mark.parametrize("field,bad",[
    ("age",19),("gender","x"),("weight_kg",0),("weight_kg",float("inf")),
    ("height_cm",float("nan")),("height_cm",-1)])
def test_bad(field,bad):
    with pytest.raises(ValueError):
        example().correct(**{field:bad})


def test_recalculate():
    a=example()
    old=Weight(day=a.day-timedelta(days=10),kg=100)
    a=a.revise(previous=(Interval(previous=old),))
    b=a.correct(weight_kg=90)
    assert b.history().current.kg==90 and b.previous==a.previous
    assert not b.suitable and b.composition is None
    assert a.history().current.kg==95


def test_fluid():
    a=example().clinical_update(Clinical(fluid="edema"))
    assert not a.suitable and a.composition is None
    assert a.history().current.fluid=="edema"


def test_duplicate():
    s=Session()
    s.add(example())
    with pytest.raises(ValueError):
        s.add(example())
    assert len(s.cases)==1


def test_wrong_case():
    s=Session()
    s.add(example())
    with pytest.raises(ValueError):
        s.save(example().revise(name="B"))


def test_no_change():
    a=example()
    assert a.correct(weight_kg=95)==a


def test_separate_food_fields():
    n=Nutrition(dislikes="Brokoli", allergies="Fındık", intolerance="Laktoz")
    assert n.excluded=="" and n.allergies=="Fındık"


def cli(monkeypatch,capsys,values):
    it=iter(values)
    monkeypatch.setattr("builtins.input",lambda _:next(it))
    main()
    return capsys.readouterr().out


def test_menu(monkeypatch,capsys):
    text=cli(monkeypatch,capsys,["10","4","","5","","6","","0","e"])
    assert "0,963" in text and "26.60" in text and "Güncel ölçüm" in text


def test_create(monkeypatch,capsys):
    text=cli(monkeypatch,capsys,["1","Deneme","","32","female","160","62,5","2","0","e"])
    assert "62.5 kg" in text and "24.41" in text and "Brokoli" not in text


def test_cancel(monkeypatch,capsys):
    text=cli(monkeypatch,capsys,["10","3","","","","85","h","2","0","e"])
    assert "95.0 kg" in text and "İptal" in text


def test_update(monkeypatch,capsys):
    text=cli(monkeypatch,capsys,["10","3","","","","85","e","2","0","e"])
    assert "27.76" in text and "Kompozisyon: Girilmedi" in text


def test_form(monkeypatch,capsys):
    text=cli(monkeypatch,capsys,["10","7","","","","Kabak","","Fındık","","","","","","2","0","e"])
    assert "Sevmedikleri: Kabak" in text and "Alerjiler: Fındık" in text


def test_clinical(monkeypatch,capsys):
    text=cli(monkeypatch,capsys,["10","8","Örnek tanı"]+[""]*9+["2","0","e"])
    assert "Bilinen tanılar: Örnek tanı" in text


def test_history(monkeypatch,capsys):
    day=(example().day-timedelta(days=7)).isoformat()
    text=cli(monkeypatch,capsys,["10","5","1",day,"102","clear","unplanned","0","e"])
    assert "%6.86" in text


def test_enter_composition(monkeypatch,capsys):
    text=cli(monkeypatch,capsys,["1","T","","70","female","160","60","6","e","DXA","","","21","","","14","15","e","0","e"])
    assert "5.47" in text and "Sıvı etkisi" in text


def test_new_tape(monkeypatch,capsys):
    text=cli(monkeypatch,capsys,["10","4","e","90","100","","","","e","0","e"])
    assert "0,900" in text


def test_empty(monkeypatch,capsys):
    assert "Önce" in cli(monkeypatch,capsys,["2","0"])


def test_sources(monkeypatch,capsys):
    assert "CDC" in cli(monkeypatch,capsys,["9","1","0"])
