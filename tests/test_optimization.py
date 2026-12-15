from decimal import Decimal as D
from itertools import product

import pytest

from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.engine.optimization import optimize
from app.services.optimization_view import preview, menu


def entry(energy="100", protein="10", na="10", fiber="5", unit="g"):
    values = [("energy", "kcal", energy), ("protein",unit,protein), ("na","mg",na), ("fiber","g",fiber)]
    ns = tuple(Nutrient(k,k,u,total([D(v) if v is not None else None])) for k,u,v in values)
    return Entry("Test","10:00",(Line(Item("A", D(100), ns), D(100)),))


def request(allowed, **targets):
    return dict(targets=targets, allowed=allowed, confirmed=True)


def test_locked_lines_and_identity():
    entries = [entry(), entry()]
    plan, data = preview(entries, request(["", "120,5 100 120.50"], energy="220.5"))
    assert data["count"] == 2
    assert data["changes"][0]["index"] == 1
    assert plan[0] == entries[0] and plan[1].lines[0].item is entries[1].lines[0].item
    assert plan[1].lines[0].grams == D("120.5")
    assert entries[1].lines[0].grams == 100


def test_multiple_goals_against_exhaustive_reference():
    entries = [entry(), entry("200","5")]
    grams = (50,100,150,200)
    for kcal, protein in product((250,310,480), (9,19,30)):
        plan, *_ = optimize(entries, request(["50 150 200"]*2, energy=str(kcal),protein=str(protein)))
        def cost(a,b):
            return ((a+2*b-kcal)/kcal)**2 + ((a/10+b/20-protein)/protein)**2
        a,b = (float(e.lines[0].grams) for e in plan)
        assert cost(a,b) == pytest.approx(min(cost(*p) for p in product(grams,repeat=2)))


def test_constraints_and_no_improvement():
    entries = [entry()]
    plan, *_ = optimize(entries,request(["50 120 150"],energy="150", na="12", fiber="6"))
    assert plan[0].lines[0].grams == 120
    assert not preview(entries,request(["150"],energy="125"))[1]["changes"]
    with pytest.raises(ValueError, match="kombinasyon yok"):
        optimize(entries,request(["150"],protein="15",na="10",fiber="6"))


def test_serving_and_incomplete_non_target():
    old = entry(protein=None).lines[0]
    line = Line(Item("Tarif",D(100),old.item.nutrients,servings=2),D(1),"porsiyon")
    entries = [Entry("A","",(line,))]
    plan, result = preview(entries,request(["80"],energy="80"))
    assert result["changes"][0]["before"] == "50"
    assert plan[0].lines[0].grams == 80
    assert result["rows"][1][1:3] == ["—","—"]
    with pytest.raises(ValueError, match="eksik"):
        optimize(entries,request(["80"],protein="10"))


@pytest.mark.parametrize("data", [
    request([""],energy="100"), request([],energy="100"), request(["100 100"],energy="100"),
    request(["10"],na="100"), request(["-10"],energy="10"), request(["10"],fat="1"),
    request(["100001"],energy="10"), request(["1"],energy="0"),request(["1"],other="10"),
    request(["NaN"],energy="1"),request(["10"],energy="10") | {"confirmed":1}
])
def test_reject(data):
    with pytest.raises(ValueError):
        optimize([entry()],data)


def test_bounds_and_units():
    with pytest.raises(ValueError, match="25.000"):
        optimize([entry()]*15, request(["50"]*15, energy="1400"))
    with pytest.raises(ValueError, match="birim"):
        optimize([entry(unit="mg")], request(["50"], protein="10"))


@pytest.mark.parametrize("answer,grams",[("e",120),("h",100)])
def test_confirm(answer,grams):
    entries = [entry()]
    inputs = iter(["120","","","","","","120","e",answer])
    menu(lambda *_:next(inputs),entries)
    assert entries[0].lines[0].grams == grams
