from dataclasses import replace
from decimal import Decimal as D
from pathlib import Path
import sqlite3
import pytest
from app.database.recipes import Recipe,soup,analysis,save,load,setup
from app.database.catalog import catalog
from app.database.usda import import_usda
from app.database.extended import extend
from app.database.portions import ingest
from app.services.case_view import run


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    path=tmp_path_factory.mktemp("recipes")
    import_usda(path)
    extend(path)
    ingest(path)
    with catalog(path) as db:
        setup(db)
    return path


def values(db,r):
    return {code:v for code,_,_,v,_ in analysis(db,r)}


def test_soup(root):
    with catalog(root) as db:
        r=soup(db)
        x=values(db,r)
        assert r.raw==1905 and r.final/r.servings==275 and len(x)==81
        assert x["energy"]==(D("953.6"),D("95360")/1650,D("953.6")/6)
        assert x["water"] is None and x["carb_available"] is None
        assert values(db,replace(r,final=r.raw))["water"][0]==D("1675.972")
        assert x["na"][0]==D("2039.5")


@pytest.mark.parametrize("changes",[dict(items=()),dict(name=" "),dict(servings=0),dict(servings=1.5),
    dict(final=D(1906)),dict(final=D(0)),dict(items=((1,D(-1)),)),dict(servings=-1)])
def test_invalid(root,changes):
    with catalog(root) as db,pytest.raises(ValueError):
        save(db,replace(soup(db),**changes))


def test_clone(root):
    with catalog(root) as db:
        a=save(db,soup(db).copy("Tarif A"))
    with catalog(root) as db:
        r=load(db,a)
        b=save(db,replace(r.copy("Tarif B"),items=r.items[:4]+r.items[5:],final=D(1645)))
        assert a!=b and len(load(db,a).items)==6
        assert values(db,load(db,b))["na"][0]==D("101.6")
        assert values(db,load(db,a))["na"][0]==D("2039.5")
        sql=(Path(__file__).resolve().parents[1]/"docs/sql_07.sql").read_text(encoding="utf8")
        assert len([x for x in db.execute(sql) if x[0] in (a,b)])==11


def test_atomic(root):
    with catalog(root) as db:
        key=save(db,soup(db).copy("Atom"))
        r=load(db,key)
        with pytest.raises(sqlite3.IntegrityError):
            save(db,replace(r,items=((99999999,D(2000)),)))
        assert load(db,key)==r
        save(db,replace(r,servings=7))
        with pytest.raises(ValueError):
            save(db,r)
        assert load(db,key).servings==7


def test_duplicate(root):
    with catalog(root) as db:
        r=soup(db).copy("Deneme")
        save(db,r)
        with pytest.raises(sqlite3.IntegrityError):
            save(db,r.copy("DENEME"))


def test_portion_menu(root,monkeypatch,capsys):
    monkeypatch.setattr("app.database.catalog.ROOT",root)
    seq=iter(["28","1","Test yumurta","2","171287","1","2","5","","2","1","7","0"])
    monkeypatch.setattr("builtins.input",lambda _:next(seq))
    run()
    text=capsys.readouterr().out
    assert "71.5000" in text and "Kaydedildi" in text


def test_demo(root,monkeypatch,capsys):
    monkeypatch.setattr("app.database.catalog.ROOT",root)
    seq=iter(["28","3","1","8","Yeni tarif","4","5","5","1645","","1","7","0"])
    monkeypatch.setattr("builtins.input",lambda _:next(seq))
    run()
    text=capsys.readouterr().out
    assert "158.9333" in text and "101.5741" not in text and "Kaydedildi" in text
