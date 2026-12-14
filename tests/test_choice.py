from datetime import timedelta
from decimal import Decimal
import pytest
from app.clinical.energy_choice import Context, choose
from app.engine.weight_history import Interval, Weight
from app.models.case import Clinical
from app.services.case_view import example
from app.services.sources import SOURCES
from main import main


def run(c=None, setting="general", risk="no", **kw):
    r = choose(c or example(),Context(setting=setting,nutrition_risk=risk,**kw))
    assert all(k in SOURCES for k in r.sources)
    return r


@pytest.mark.parametrize("kg,expected",[(95,"1823.75"),(85,"1723.75"),(70,"1573.75")])
def test_current(kg,expected):
    r=run(example().correct(weight_kg=kg))
    assert r.kind=="REE" and r.kcal==Decimal(expected)


@pytest.mark.parametrize("setting",["general","sport","ward","icu"])
def test_measurement(setting):
    r=run(setting=setting,measured_ree=1600,risk="yes")
    assert r.kcal==1600 and r.kind=="Ölçülen REE" and r.checks


@pytest.mark.parametrize("value",[0,-100,"NaN","Infinity"])
def test_invalid(value):
    with pytest.raises(ValueError):
        run(measured_ree=value)


@pytest.mark.parametrize("s",["general","ward","sport"])
@pytest.mark.parametrize("risk",["yes","unknown"])
def test_risk(s,risk):
    assert run(setting=s,risk=risk).kcal is None


@pytest.mark.parametrize("fluid",["edema","unknown","ascites"])
def test_fluid(fluid):
    assert run(example().clinical_update(Clinical(fluid=fluid))).kcal is None


@pytest.mark.parametrize("age,multi,expected",[(64,"yes",None),(65,"yes",1890),(72,"no",None),(72,"unknown",None)])
def test_ward(age,multi,expected):
    r=run(example().correct(age=age,weight_kg=70),"ward",polymorbid=multi)
    assert r.kcal==expected
    if expected:
        assert r.kind=="TEE"


def test_ward_obesity():
    assert run(example().correct(age=72),"ward",polymorbid="yes").kcal is None


def test_elder():
    assert "geri22" in run(example().correct(age=65)).sources


def test_athlete():
    assert run(setting="sport").kcal==Decimal("1847.44")


def test_no_ffm():
    assert run(example().correct(weight_kg=80),"sport").kcal is None


@pytest.mark.parametrize("field,value",[("gender","unknown"),("weight_kg",45),("age",79)])
def test_skip(field,value):
    assert run(example().correct(**{field:value})).kcal is None


def test_free_text():
    assert run(example().clinical_update(Clinical(fluid="clear",diagnoses="Test"))).kcal is None


def test_loss():
    c=example()
    i=Interval(previous=Weight(day=c.day-timedelta(days=90),kg=102,fluid="clear"),intent="unplanned")
    r=run(c.revise(previous=(i,)))
    assert "glim_2025" in r.sources and r.kcal is None and "Tarama yanıtı" in str(r.checks)


def test_icu():
    r=run(setting="icu",ventilated="yes")
    assert r.kcal is None and "19" in r.reason


def test_special():
    assert run(setting="special").kcal is None


def test_ui(monkeypatch,capsys):
    keys=iter(["10","13","1","h","","0","e"])
    monkeypatch.setattr("builtins.input",lambda _:next(keys))
    main()
    assert "REE: 1823.75" in capsys.readouterr().out
