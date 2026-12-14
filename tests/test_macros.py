import pytest
from decimal import Decimal as D
from app.engine.macros import PROFILES, feasible, distribute, number
from app.services.macro_view import show_macros
from app.services.case_view import example, run

course, tuber, amdr = [x[1] for x in PROFILES.values()]


def test_limits():
    assert feasible(course) == ((50,60),(15,20),(25,30))
    assert feasible(tuber)==tuber
    assert feasible(amdr)==amdr
    assert feasible(tuber,((50,55),(0,100),(0,100)))[0]==(50,55)


@pytest.mark.parametrize("bad",["1e2","-1","NaN","Inf","0.001","1,2,3","",None,True])
def test_number(bad):
    with pytest.raises(ValueError):
        number(bad)


@pytest.mark.parametrize("bad",[(),((10,20),)*3,((35,40),)*3,
    ((40,39),(10,30),(10,50)),((0,101),)*3])
def test_conflict(bad):
    with pytest.raises(ValueError):
        feasible(bad)


def test_no_overlap():
    with pytest.raises(ValueError,match="Protein"):
        feasible(course,((0,100),(10,14),(0,100)))


@pytest.mark.parametrize("shares",[(50,20,30),(60,15,25),(55,17,28),("52,5","17.5",30)])
@pytest.mark.parametrize("energy",[1970,2000,"1969,65"])
def test_totals(shares,energy):
    rows=distribute(energy,course,shares)
    assert sum(r[0] for r in rows)==number(energy)
    assert all(lo<=g<=hi for k,g,lo,hi in rows)


@pytest.mark.parametrize("shares",[(45,20,35),(55,20,26),(50,20,29),(60,10,30),(50,50)])
def test_outside(shares):
    with pytest.raises(ValueError):
        distribute(2000,course,shares)


@pytest.mark.parametrize("seq,expected",[
    (["1","2000","1","55 17 28","2","1800",""],"247.50 g"),
    (["1","2000","2","45 20 35",""],"225.00 g"),
    (["1","2000","3","60 10 30",""],"300.00 g"),
    (["1","2000","4","50 55","15 20","25 30","55 17 28",""],"275.00 g"),
    (["1","2000","5","2","50 55","15 20","25 30","55 17 28",""],"85.00 g"),
    (["2","e","e","h","1","2","","1","55 17 28",""],"1969.65 kcal/gün • %100")])
def test_view(seq,expected,capsys):
    it=iter(seq)
    show_macros(example(),lambda _:next(it))
    assert expected in capsys.readouterr().out


def test_stress(monkeypatch,capsys):
    seq=iter(["10","16","1","8","","","e","17","0","e"])
    monkeypatch.setattr("builtins.input",lambda _:next(seq))
    run()
    assert "Aktif klinik stres kaydı var" in capsys.readouterr().out
