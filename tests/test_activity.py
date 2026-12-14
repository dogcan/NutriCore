from decimal import Decimal as D
import pytest
from app.clinical.activity import estimate
from app.clinical.energy_choice import Context
from app.services.case_view import example
from app.services.activity_view import show_activity

general = Context(setting="general", nutrition_risk="no")


@pytest.mark.parametrize("mode,total", [("1","2188.50"), ("2","2553.25")])
def test_presets(mode,total):
    r = estimate(example(), general, mode)
    assert r.total == D(total) and r.source == "msj90"
    with pytest.raises(ValueError):
        estimate(example(), general, mode, "1.4")


@pytest.mark.parametrize("value,label", [("1,40","Sedanter"),("1.69","Sedanter"),
    ("1.70","Aktif"),("1.99","Aktif"),("2","Çok"),("2.40","Çok")])
def test_range(value,label):
    r = estimate(example(), general, "3", value)
    assert r.label.startswith(label) and r.source == "fao04"
    assert r.total == r.base * D(value.replace(",", "."))


@pytest.mark.parametrize("bad", [None,"","NaN","Inf","1.2","1.39","2.41","1.699","1e0","-1",True])
def test_invalid(bad):
    with pytest.raises(ValueError):
        estimate(example(),general,"3",bad)


@pytest.mark.parametrize("setting",["sport","icu","ward","special"])
def test_profile(setting):
    with pytest.raises(ValueError):
        estimate(example(),Context(setting=setting,nutrition_risk="no"),"1")


@pytest.mark.parametrize("extra",[{},dict(nutrition_risk="yes"),dict(nutrition_risk="no",measured_ree=1400)])
def test_risk(extra):
    with pytest.raises(ValueError):
        estimate(example(),Context(setting="general",**extra),"2")


@pytest.mark.parametrize("answers,expected", [(["e","h","1"],"2188.50"),(["e","h","2"],"2553.25"),
    (["e","h","3","1,7"],"Schofield"),(["e",""],"Risk dışlanmadı"),(["h"],"menü 13")])
def test_view(answers,expected,capsys):
    seq = iter(answers)
    show_activity(example(),lambda _:next(seq))
    assert expected in capsys.readouterr().out


@pytest.mark.parametrize("mode,total",[("1","2334.5244"),("2","2723.6118")])
def test_harris(mode,total,capsys):
    r = estimate(example(),general,mode,equation="hb84")
    assert r.total == D(total) and r.source == "hb84"
    seq = iter(["e","h","4",mode])
    show_activity(example(),lambda _:next(seq))
    out = capsys.readouterr().out
    assert "Roza–Shizgal" in out and f"{r.total:.2f}" in out


@pytest.mark.parametrize("mode,key",[("3","hb84"),("1","hb_table")])
def test_incompatible(mode,key):
    with pytest.raises(ValueError):
        estimate(example(),general,mode,equation=key)
