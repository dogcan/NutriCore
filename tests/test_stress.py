import pytest
from app.clinical.stress import FLAGS, lesson, review
from app.services.case_view import example, run
from app.services.stress_view import stress_menu


@pytest.mark.parametrize("flag",list("123456789"))
def test_each(flag):
    assert flag in FLAGS
    assert review(flag).flags == (flag,)


@pytest.mark.parametrize("bad",["","0","10","x","1 -1"])
def test_bad_flag(bad):
    with pytest.raises(ValueError):
        review(bad)


@pytest.mark.parametrize("bad",["NaN","inf","-2","1e2","46","24.99","38,0.1"])
def test_bad_temp(bad):
    with pytest.raises(ValueError):
        review("1",bad)


@pytest.mark.parametrize("bad",["0","-1","20001","NaN","1e3"])
def test_bad_measurement(bad):
    with pytest.raises(ValueError):
        review("8","",bad)


def test_overlap():
    r = review("1,2 1 8","38,5","1720")
    assert r.flags == ("1","2","8") and r.temperature == 38.5 and r.measured == 1720
    assert [total for _,total in lesson()] == [1650,1800,1950]


def test_records(capsys):
    c = example()
    d = {}
    def press(*keys):
        seq = iter(keys)
        stress_menu(c,lambda _:next(seq),d)
    press("1","8,9","","1720","e")
    key = c.name.casefold()
    old = d[key]
    assert "1720 kcal/gün" in capsys.readouterr().out
    press("2")
    press("3","h")
    press("1","1","39","","h")
    assert d[key] is old
    press("3","e")
    assert not d


@pytest.mark.parametrize("menu",["12","13","14","15"])
def test_guard(menu,monkeypatch,capsys):
    seq = iter(["10","16","1","1,7","38,5","","e",menu,"0","e"])
    monkeypatch.setattr("builtins.input",lambda _:next(seq))
    run()
    assert "Aktif klinik stres kaydı var" in capsys.readouterr().out
