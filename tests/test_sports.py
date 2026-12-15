from decimal import Decimal as D

import pytest

from app.clinical.sports import evaluate
from app.engine.daily import Entry, analyze_day
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.services.profile_view import menu

DATA = dict(profile="high", age="30", kg="50", start="09:00", end="10:00",
            matched=True, scope=True, eligible=True)


def meal(at="", **changes):
    values = dict(carb_total="320", carb_available="300", protein="70",
                  leu="1", ile="0.1", val="0.35") | changes
    ns = tuple(Nutrient(k,k,"g",total([D(v) if v is not None else None])) for k,v in values.items())
    return Entry("Test",at,(Line(Item("X",D(100),ns),D(100)),))


def run(entries, **changes):
    return evaluate(entries, analyze_day(entries), DATA | changes)


@pytest.mark.parametrize("profile,low,high", [("light",150,250),("moderate",250,350),
                                              ("high",300,500),("very_high",400,600)])
def test_ranges(profile, low, high):
    result = run([meal()], profile=profile, protein="75,5")
    assert result["carbs"][2:4] == (low,high)
    assert result["protein"] == (70,D("1.4"),70,100,"Aralıkta",D("75.5"),D("-5.5"))
    assert result["totals"][-1] == D("1.45")


def test_times_and_missing():
    out = run([meal(at) for at in ("08:45","09:00","09:59","10:00","")])
    assert [row[2] for row in out["meals"]] == ["15 dk önce","Antrenmanda","Antrenmanda","0 dk sonra","Saat yok"]
    out = run([meal(),meal(val=None,carb_available=None)], carbs="400")
    assert out["totals"] == (640,None,140,2,None)
    assert out["carbs"][4:] == ("Veri eksik",400,None)
    assert run([meal(protein="100.00001")])["protein"][4] == "Üzerinde"


@pytest.mark.parametrize("changes", [dict(profile=""),dict(kg="0"),dict(age="19"),dict(eligible=1),
    dict(scope=False),dict(matched=0),dict(start="09:01"),dict(end="24:00"),dict(end="08:00"),
    dict(protein="-1"),dict(carbs="0"),dict(start="09:00+03:00")])
def test_rejected(changes):
    with pytest.raises(ValueError):
        run([meal()], **changes)


def test_console(capsys):
    inputs = iter(["3","30","e","e","e","50","09:00","10:00","",""])
    menu(lambda *_: next(inputs), [meal()], sport=True)
    assert "300–500" in capsys.readouterr().out
