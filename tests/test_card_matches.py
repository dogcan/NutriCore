from decimal import Decimal as D
import sqlite3
import pytest
from app.database.catalog import catalog
from app.database.batch_cards import save
from app.database.card_matches import Match, build, candidates, read_profile, save_profile, setup
from app.database.portions import food
from app.database.recipes import analysis
from app.database.usda import import_usda
from app.engine.batch import standard
from app.services.match_view import match_menu


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    path = tmp_path_factory.mktemp("matches")
    import_usda(path)
    with catalog(path) as db:
        setup(db)
        save(db,standard(1))
        save(db,standard(1),1)
    return path


def demo(oil="171413"):
    return [Match(fdc,"yaklaşık",D(60) if i==4 else None)
            for i,fdc in enumerate(["172420","169761",oil,"170459","167746","173468"])]


@pytest.mark.parametrize("idx",range(1,11))
def test_candidates(root,idx):
    with catalog(root) as db:
        for line in standard(idx).lines:
            ids = candidates(line.name)
            assert ids
            for fdc in ids:
                assert food(db,fdc)[1]


@pytest.mark.parametrize("each",[None,D(0),D(-1),D("NaN"),D("Infinity")])
def test_invalid_each(root,each):
    with catalog(root) as db, pytest.raises(ValueError):
        mm = demo()
        mm[4] = Match("167746","yüksek",each)
        build(db,standard(1),mm)


@pytest.mark.parametrize("bad",[None,Match("171413","?"),Match("171413","yüksek",D(1)),Match("999999999","düşük")])
def test_bad_match(root,bad):
    with catalog(root) as db, pytest.raises(ValueError):
        mm = demo()
        mm[2] = bad
        build(db,standard(1),mm)


def test_missing(root):
    with catalog(root) as db, pytest.raises(ValueError):
        build(db,standard(1),demo()[:-1])


@pytest.mark.parametrize("oil,energy,na",[("171413","141.25","198.44"),("173410","132.90","230.49")])
def test_recipe(root,oil,energy,na):
    with catalog(root) as db:
        r = build(db,standard(1),demo(oil))
        assert r.items[4][1]==15
        rows = {code:v for code,_,_,v,_ in analysis(db,r)}
        assert rows["energy"][0]==D(energy)
        assert rows["na"][0]==D(na)
        assert rows["carb_available"] is None


def test_profiles(root):
    with catalog(root) as db:
        first = save_profile(db,1,"A",demo())
        second = save_profile(db,1,"B",demo("173410"))
        assert read_profile(db,1,first)==demo()
        assert read_profile(db,1,second)==demo("173410")
        with pytest.raises(ValueError):
            read_profile(db,2,first)
        with pytest.raises(sqlite3.IntegrityError):
            save_profile(db,1,"A",demo())
        assert read_profile(db,1,first)==demo()


def test_cli(root,monkeypatch,capsys):
    monkeypatch.setattr("app.database.catalog.ROOT",root)
    answers = iter(["1","0"]+["1","1"]*4+["1","60","e","1","1","1","1","3","5","1","3","Test"])
    match_menu(lambda *_:next(answers))
    out = capsys.readouterr().out
    assert "141.2500" in out and "132.9000" in out and "Kaydedildi" in out
