from decimal import Decimal as D
import pytest
from app.engine.composition import Composition as C, calculate, compare_ewgsop
from app.models.patient import Patient
from app.services.examples import main


def patient(gender="female", age=72):
    return Patient(age=age, gender=gender, height_cm=160, weight_kg=60)


@pytest.mark.parametrize("data", [{"fm_kg":21}, {"fat_pct":35}, {"ffm_kg":39}])
def test_two_compartments(data):
    r = calculate(patient(), C(**data))
    assert r["FM"] == 21 and r["FFM"] == 39 and r["BFP"] == 35
    assert r["FMI"] + r["FFMI"] == D("23.4375")


@pytest.mark.parametrize("data", [
    {"method":"BIA","water_l":65}, {"method":"BIA","frequency_khz":50},
    {}, {"fat_pct":0}, {"fat_pct":100}, {"fat_pct":"NaN"}, {"fm_kg":60},
    {"ffm_kg":61}, {"grip_kg":-1}, {"smm_kg":19,"asm_kg":22},
    {"asm_kg":30,"ffm_kg":20}, {"fat_pct":35,"fm_kg":21},
    {"method":"BIA","phase_deg":5}, {"water_l":30}, {"abc":3},
])
def test_reject(data):
    with pytest.raises(ValueError):
        calculate(patient(), C(**data))


@pytest.mark.parametrize("gender,asm,grip,low", [
    ("female",14.08,16,False), ("female",14.0799,15.99,True),
    ("male",17.92,27,False), ("male",17.9199,26.99,True),
])
def test_cutoff(gender, asm, grip, low):
    m = C(method="DXA", asm_kg=asm, grip_kg=grip, compare=True, fluid="clear")
    assert compare_ewgsop(patient(gender),m) == {"ASMI":low,"Kavrama":low}


@pytest.mark.parametrize("change", [{"fluid":"unknown"},{"method":"BIA"},{"compare":False},{"fluid":"affected"}])
def test_no_index_flag(change):
    args = dict(method="DXA",fluid="clear",compare=True,asm_kg=14)
    assert compare_ewgsop(patient(), C(**(args|change))) == {}


def test_no_fake_asm():
    assert "ASMI" not in calculate(patient(),C(smm_kg=20))


def test_age():
    assert compare_ewgsop(patient(age=64),C(grip_kg=10,compare=True)) == {}


def test_menu(monkeypatch,capsys):
    answers=iter(["9","1","2","4","0","0"])
    monkeypatch.setattr("builtins.input",lambda _:next(answers))
    main()
    text=capsys.readouterr().out
    assert "26.60" in text and "5.47" in text and "EWGSOP2" in text


def test_input(monkeypatch,capsys):
    answers=iter(["9","3","72","female","160","60","DXA","","","21","","","14,08","16","clear","e","0","0"])
    monkeypatch.setattr("builtins.input",lambda _:next(answers))
    main()
    assert capsys.readouterr().out.count("eşik altında değil")==2
