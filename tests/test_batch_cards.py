from decimal import Decimal as D
import sqlite3
import pytest
from app.engine.batch import Line, standard
from app.database.batch_cards import setup, save, load
from app.services.batch_view import batch_menu


@pytest.mark.parametrize("key",range(1,11))
def test_templates(key):
    card = standard(key)
    assert card.kind == "TBS" and "Ek 6" in card.source
    assert card.portion is None
    assert all(line.scale(1000) == (line.net * 1000,None,None) for line in card.lines)


@pytest.mark.parametrize("count",[1,10,100,1000])
def test_lemon(count):
    card = standard(1)
    assert card.lines[4].unit == "adet"
    assert card.lines[4].scale(count)[0] == D(count)/4
    assert sum(x.scale(count)[0] for x in card.lines if x.unit=="g") == D("35.5")*count


@pytest.mark.parametrize("count",[True,0,-1,1.5,10001])
def test_size(count):
    with pytest.raises(ValueError):
        standard(1).lines[0].scale(count)


@pytest.mark.parametrize("bad",["100","-1","NaN","Infinity","101"])
def test_bad_waste(bad):
    with pytest.raises(ValueError):
        Line("X",D(1),"g",D(bad))


def test_gross():
    assert Line("X",D(80),"g",D(20)).scale(1000) == (80000,100000,20000)
    assert Line("X",D(80),"g",D(0)).scale(1) == (80,80,0)
    with pytest.raises(ValueError):
        Line("X",D(1),"adet",D(10))


def test_snapshot():
    db = sqlite3.connect(":memory:")
    setup(db)
    first = save(db,standard(1))
    second = save(db,standard(2),first)
    assert load(db,first) == standard(1)
    assert load(db,second) == standard(2)
    with pytest.raises(ValueError):
        save(db,standard(1),first)
    db.close()


def test_cli(tmp_path,monkeypatch,capsys):
    monkeypatch.setattr("app.database.catalog.ROOT",tmp_path)
    answers = iter(["1","1","100","5","250","6","Test","Ev"])
    batch_menu(lambda *_: next(answers))
    out = capsys.readouterr().out
    assert "25.00 adet" in out and "25000 g" in out
    answers = iter(["2","1","1000",""])
    batch_menu(lambda *_: next(answers))
    assert "250000 g" in capsys.readouterr().out
