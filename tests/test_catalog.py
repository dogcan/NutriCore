from pathlib import Path
import sqlite3
import pytest
from app.database.catalog import catalog,check,totals
from app.services.case_view import run


@pytest.mark.parametrize("demo,expected",[(True,(3,14,6)),(False,(0,14,0))])
def test_reopen(tmp_path,demo,expected):
    for _ in range(2):
        with catalog(tmp_path,demo) as db:
            assert check(db)==expected
            assert db.execute("PRAGMA foreign_keys").fetchone()==(1,)


def test_persist(tmp_path):
    with catalog(tmp_path) as db:
        db.execute("INSERT INTO sources VALUES(1,'A','1','test',NULL)")
    with catalog(tmp_path) as db:
        assert db.execute("SELECT provider FROM sources").fetchone()==("A",)


def test_separate(tmp_path):
    with catalog(tmp_path,True):
        pass
    (tmp_path/"practice.sqlite3").rename(tmp_path/"foods.sqlite3")
    with pytest.raises(ValueError),catalog(tmp_path):
        pass


def test_rollback(tmp_path):
    with pytest.raises(sqlite3.IntegrityError),catalog(tmp_path,True) as db:
        db.execute("DELETE FROM portions")
        db.execute("DELETE FROM sources")
    with catalog(tmp_path,True) as db:
        assert db.execute("SELECT COUNT(*) FROM portions").fetchone()==(3,)


@pytest.mark.parametrize("bad",[0,-1,None,True,"NaN","inf","abc",100001])
def test_grams(tmp_path,bad):
    with catalog(tmp_path,True) as db,pytest.raises(ValueError):
        totals(db,[(1,bad)],"na")


@pytest.mark.parametrize("items,code,expected",[
    ([(1,150)],"protein",(30,[])), ([(2,150)],"protein",(37.5,[])),
    ([(1,150)],"na",(0,[])), ([(2,150)],"na",(None,[2])),
    ([(2,150),(3,100)],"na",(None,[2])), ([(1,100)],"ca",(None,[1])),
    ([(3,100),(1,150)],"protein",(38,[]))])
def test_totals(tmp_path,items,code,expected):
    with catalog(tmp_path,True) as db:
        assert totals(db,items,code)==expected


@pytest.mark.parametrize("query",[
    "UPDATE food_nutrients SET amount=-1",
    "UPDATE food_nutrients SET amount='error'",
    "UPDATE food_nutrients SET quality='measured' WHERE amount IS NULL",
    "UPDATE food_nutrients SET quality='trace' WHERE amount IS NOT NULL",
    "UPDATE portions SET grams=0",
    "UPDATE nutrients SET unit='bad'",
    "UPDATE foods SET name=' '",
    "UPDATE foods SET source_id=99",
    "UPDATE foods SET external_id='same'",
    "UPDATE aliases SET verified=2",
    "UPDATE sources SET license=''"])
def test_integrity(tmp_path,query):
    with catalog(tmp_path,True) as db,pytest.raises(sqlite3.IntegrityError):
        db.execute(query)


def test_lessons(tmp_path):
    sql=(Path(__file__).resolve().parents[1]/"docs/sql_01.sql").read_text(encoding="utf-8")
    with catalog(tmp_path,True) as db:
        db.executescript(sql)
        assert db.execute("SELECT name FROM composition WHERE code='na' AND per_100g IS NULL").fetchall()==[("Örnek A",)]


def test_main(monkeypatch,tmp_path,capsys):
    monkeypatch.setattr("app.database.catalog.ROOT",tmp_path)
    seq=iter(["22","1","22","2","2","150","0"])
    monkeypatch.setattr("builtins.input",lambda _:next(seq))
    run()
    out=capsys.readouterr().out
    assert "37.50 g" in out and "Sodyum Bilinmiyor" in out and "0 besin |" in out
