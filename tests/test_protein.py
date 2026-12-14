from decimal import Decimal as D
import pytest
from app.engine.protein import compare_protein
from app.engine.macros import PROFILES
from app.services.case_view import example, run
from app.services.protein_view import show_protein

course = PROFILES["1"][1]


@pytest.mark.parametrize("low,high,expected",[
    ("1,2","1,5",(96,100)),("1.25",2,(100,100)),("1.26",2,None),
    (0.5,0.9,None),(1,1.1,(80,88)),(0.5,2,(75,100))])
def test_intersection(low,high,expected):
    r = compare_protein(80,2000,course,low,high)
    assert r.macro == (75,100) and r.overlap==expected and not r.reference


@pytest.mark.parametrize("value",["0.83",1,"1.3"])
def test_point(value):
    r = compare_protein(80,2000,course,value)
    assert r.reference and r.overlap is None and r.grams[0]==80*D(str(value))


@pytest.mark.parametrize("args",[(0,2000,1,2),(501,2000,1,2),(80,0,1,2),(80,20001,1,2),
    (80,2000,2,1),(80,2000,0,1),(80,2000,-1,1),(80,2000,1,6),
    (80,2000,"NaN",1),(80,2000,"1e0",1)])
def test_invalid(args):
    kg,e,a,b=args
    with pytest.raises(ValueError):
        compare_protein(kg,e,course,a,b)


def test_tightened():
    assert compare_protein(80,2000,((55,55),(10,30),(25,25)),1,2).macro==(100,100)


def view(seq,c=None):
    it=iter(seq)
    show_protein(c or example(),lambda _:next(it))


@pytest.mark.parametrize("k,kind,expected",[
    ("1","1","66.4 g/gün"),("2","1","80–96"),("3","1","Ortak aralık yok"),
    ("4","1","64 g/gün"),("5","4","80–96"),("6","3","96–120")])
def test_guides(k,kind,expected,capsys):
    view(["1",kind,"80","2000","1",k,"e"])
    assert expected in capsys.readouterr().out


@pytest.mark.parametrize("seq",[["1","1","80","2000","1","6"],["1","2","80","2000","1","3"],
    ["2","e","2000","1","2"],["2","e","2000","1","5"]])
def test_scope(seq):
    with pytest.raises(ValueError):
        view(seq,example().correct(weight_kg=70))


def test_active(capsys):
    view(["2","e","2000","1","1","e"],example().correct(weight_kg=70))
    assert "58.1 g/gün" in capsys.readouterr().out


def test_stress(monkeypatch,capsys):
    it=iter(["10","16","1","8","","","e","18","0","e"])
    monkeypatch.setattr("builtins.input",lambda _:next(it))
    run()
    assert "Aktif klinik stres kaydı var" in capsys.readouterr().out
