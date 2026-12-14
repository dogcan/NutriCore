import pytest
from app.engine.fluid import intake, reference, classroom, sweat, recorded_balance
from app.services.fluid_view import show_fluid
from app.services.case_view import example, run


@pytest.mark.parametrize("age,sex,total,drinks",[(20,"male",2500,None),(64,"female",2000,None),
    (65,"female",2000,1600),(75,"male",2500,2000)])
def test_reference(age,sex,total,drinks):
    assert reference(age,sex)==(total,drinks)


@pytest.mark.parametrize("raw",["",None,"-1","NaN","Inf","1e2","1,2.3","30001",True])
def test_invalid(raw):
    with pytest.raises(ValueError):
        intake(raw,0,0)


def test_water():
    assert intake(1200,400,600)==(1600,2200)
    assert classroom(80,2000)==(2400,2800,2000)


@pytest.mark.parametrize("volume,expected",[(0,1500),(1500,0),(2000,-500)])
def test_balance(volume,expected):
    assert recorded_balance(2000,volume,500)==expected


@pytest.mark.parametrize("args",[(0,79,60,0,0),(80,0,60,0,0),(80,81,60,0,0),
    (80,79,0,0,0),(80,79,60,-1,0),(80,79,60,0,-1)])
def test_bad_sweat(args):
    with pytest.raises(ValueError):
        sweat(*args)


def test_sweat():
    assert sweat(80,"79,2",60,500,100)==(1200,1200,1)
    assert sweat(80,80,30,400,0)==(400,800,0)


@pytest.mark.parametrize("op",["2","3","4"])
def test_limited(op,capsys):
    show_fluid(example(),lambda _:op,True)
    assert "yapılmadı" in capsys.readouterr().out


@pytest.mark.parametrize("seq,expected",[
    ("1 1200 400 600","2200.00"),("2 e","2500 mL"),("3 1 80 2000","2400.00–2800.00"),
    ("4 80 79,2 60 500 100","1200.00 mL/saat"),("5 2000 1600 500","-100.00"),
    ("6","diyaliz")])
def test_menu(seq,expected,capsys,monkeypatch):
    it=iter(["10","19",*seq.split(),"0","e"])
    monkeypatch.setattr("builtins.input",lambda _:next(it))
    run()
    assert expected in capsys.readouterr().out
