from decimal import Decimal as D
import pytest
from app.services.case_view import example
from app.clinical.goals import calculate_goal
from app.services.goal_view import show_goal

tee = D("2188.50")


@pytest.mark.parametrize("pct,kg",[(None,None),("5",D("90.25")),("10",D("85.50"))])
def test_independent(pct,kg):
    r = calculate_goal(example(),tee,"2",percent=pct)
    assert r.energy == D("1969.65") and r.weight == kg


@pytest.mark.parametrize("amount",[None,0,-1,501,"1.5","NaN","1e2",True,"+10",""])
def test_invalid(amount):
    with pytest.raises(ValueError):
        calculate_goal(example(),tee,"3",amount)


@pytest.mark.parametrize("mode,amount,pct",[("1",None,"5"),("2",100,None),
    ("3",100,"20"),("4",100,None),("5",None,None)])
def test_conflict(mode,amount,pct):
    with pytest.raises(ValueError):
        calculate_goal(example(),tee,mode,amount,pct)


@pytest.mark.parametrize("base,amount",[("1500",300),("1500",301),("1800",451),("NaN",10),("0",10)])
def test_limits(base,amount):
    with pytest.raises(ValueError):
        calculate_goal(example(),D(base),"3",amount)


def test_boundary():
    assert calculate_goal(example(),D(2000),"3",500).energy == 1500
    assert calculate_goal(example(),D(1500),"3",299).energy == 1201


def test_gain():
    c = example().correct(weight_kg=70)
    assert calculate_goal(c,tee,"4",300).energy == tee + 300
    with pytest.raises(ValueError):
        calculate_goal(c,tee,"2")


@pytest.mark.parametrize("answers,output",[
    ("e e h 1 2 10","85.50 kg"),("e e h 1 1","2188.50 kcal/gün"),
    ("e e h 4 1 3 300 5","2034.52 kcal/gün"),("e e h 3 1,70 1","3337.00 kcal/gün"),
    ("h","Önce risk"),("e e e","Risk dışlanmadı"),("e h","menü 13")])
def test_menu(answers,output,capsys):
    seq = iter(answers.split())
    show_goal(example(), lambda _:next(seq))
    text = capsys.readouterr().out
    assert output in text
    assert ("| Senaryo" in text) == answers.startswith("e e h")
