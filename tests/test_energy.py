from decimal import Decimal as D
import pytest
from app.engine.energy import compare, pal_total
from app.services.case_view import example
from app.models.case import Clinical
from app.services.energy_view import energy_menu
from app.services.sources import SOURCES
from main import main


def values(case, lbm=None):
    rows,_ = compare(case,lbm)
    assert all(r.source in SOURCES for r in rows)
    return {r.source:r.kcal for r in rows}


@pytest.mark.parametrize("key,expected",[
    ("msj90","1823.75"), ("fao04","1962.94"), ("henry05","1892.75"),
    ("who85","1981"), ("cunn80","1996"), ("cunn91","1847.44"),
    ("hb84","1945.437")
])
def test_demo_equations(key,expected):
    assert values(example(),68)[key]==D(expected)


@pytest.mark.parametrize("sex,age,who,sch,henry",[
    ("female",29,1378,1375.68,1326),
    ("female",30,1351,1333.16,1282.4),
    ("female",59,1351,1333.16,1282.4),
    ("female",60,1226,1203.42,1195.5),
    ("male",29,1597,1595.62,1477.8),
    ("male",30,1575,1561.42,1412.6),
    ("male",59,1575,1561.42,1412.6),
    ("male",60,1297,1290.36,1293.6),
])
def test_age_tables(sex,age,who,sch,henry):
    r=values(example().correct(gender=sex,age=age,weight_kg=60,height_cm=160))
    assert [r[k] for k in ("who85","fao04","henry05")]==[D(str(x)) for x in (who,sch,henry)]


@pytest.mark.parametrize("age,ok",[(20,True),(78,True),(79,False)])
def test_mifflin_age(age,ok):
    assert ("msj90" in values(example().correct(age=age)))==ok


def test_female():
    r=values(example().correct(gender="female",age=30,height_cm=160,weight_kg=60))
    assert r["msj90"]==1289
    assert r["hb84"]==D("1368.193")
    assert "hb_table" not in r


@pytest.mark.parametrize("bad",["NaN","Infinity",0,-1,1.2,2.41])
def test_reject_pal(bad):
    with pytest.raises(ValueError):
        pal_total(example(),bad)


@pytest.mark.parametrize("factor",["1.4","1.6","2.4"])
def test_pal(factor):
    assert pal_total(example(),factor)==D("1962.94")*D(factor)


@pytest.mark.parametrize("fluid",["unknown","edema","ascites"])
def test_fluid(fluid):
    c=example().clinical_update(Clinical(fluid=fluid))
    assert not values(c)
    with pytest.raises(ValueError):
        pal_total(c,1.5)


def test_missing_sex():
    assert not values(example().correct(gender="unknown"))


def test_missing_ffm():
    assert "cunn91" not in values(example().revise(composition=None))


@pytest.mark.parametrize("lbm",[0,-4,95,100,"NaN"])
def test_lbm(lbm):
    with pytest.raises(ValueError):
        compare(example(),lbm)


@pytest.mark.parametrize("keys,yes,no",[
    (["1","","","1,6","e"], "3140.70","Stres faktörü:"),
    (["2","1800","","h"], "+23.75", "TEE ="),
    (["3","1800"], "Ölçülmüş", "Simülasyon:"),
    (["3","","25"], "2375.00", "TEE ="),
    (["1","","","1,2"], "kontrol et", "TEE =")
])
def test_options(monkeypatch,capsys,keys,yes,no):
    inputs=iter(keys)
    monkeypatch.setattr("builtins.input",lambda _:next(inputs))
    energy_menu(example())
    out=capsys.readouterr().out
    assert yes in out and no not in out


def test_active_menu(monkeypatch,capsys):
    inputs=iter(["10","12","1","","","","h","0","e"])
    monkeypatch.setattr("builtins.input",lambda _:next(inputs))
    main()
    assert "1823.75" in capsys.readouterr().out


def test_single_harris():
    rows,_ = compare(example(),68)
    assert "hb_table" not in values(example(),68)
    assert [r.source for r in rows if "Harris" in r.name] == ["hb84"]
