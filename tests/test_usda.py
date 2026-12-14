import pytest
from pathlib import Path
from app.database import usda
from app.database.catalog import catalog,check,totals


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    directory=tmp_path_factory.mktemp("real")
    assert usda.import_usda(directory)
    return directory


def test_duplicate(root):
    assert usda.import_usda(root) is False
    with catalog(root) as db:
        assert check(db)==(7793,14,99136)
        assert db.execute("SELECT count(*) FROM sources").fetchone()[0]==1


@pytest.mark.parametrize("term",["171287","Egg, whole, raw, fresh","EGG, WHOLE, RAW, FRESH"])
def test_egg(root,term):
    with catalog(root) as db:
        assert ("171287","Egg, whole, raw, fresh",143,12.56) in usda.search(db,term)


def test_sql(root):
    with catalog(root) as db:
        db.executescript((Path(__file__).resolve().parents[1]/"docs/sql_02.sql").read_text(encoding="utf-8"))
        assert db.execute("SELECT count(*) FROM composition WHERE code='na' AND per_100g IS NULL").fetchone()[0]==84
        assert db.execute("SELECT count(*) FROM composition WHERE code='carb_available' AND per_100g IS NOT NULL").fetchone()[0]==0
        assert db.execute("SELECT count(*) FROM composition WHERE per_100g IS NULL AND code!='carb_available'").fetchone()[0]==2173
        i=db.execute("SELECT id FROM foods WHERE external_id='171287'").fetchone()[0]
        assert totals(db,[(i,100)],'carb_available')==(None,[i])


def test_practice(root):
    with catalog(root,True) as db:
        assert not usda.search(db,'egg')
        assert check(db)==(3,14,6)


def test_hash(tmp_path):
    file=tmp_path/"wrong.zip"
    file.write_bytes(b'wrong')
    with pytest.raises(ValueError,match="SHA-256"):
        usda.import_usda(tmp_path,file)
    assert not (tmp_path/"foods.sqlite3").exists()


def test_rollback(tmp_path,monkeypatch):
    with catalog(tmp_path) as db:
        db.execute("INSERT INTO sources VALUES(1,'local','1','test',NULL)")
    def interrupt(db,z,sid):
        db.execute("INSERT INTO foods VALUES(1,?,'1','Test','raw')",(sid,))
        raise ValueError("interrupted")
    monkeypatch.setattr(usda,"load",interrupt)
    with pytest.raises(ValueError,match="interrupted"):
        usda.import_usda(tmp_path)
    with catalog(tmp_path) as db:
        assert check(db)==(0,14,0)
        assert db.execute("SELECT provider FROM sources").fetchall()==[("local",)]


def test_invalid_unit(tmp_path):
    with catalog(tmp_path) as db:
        db.execute("UPDATE nutrients SET unit='mg' WHERE code='protein'")
    with pytest.raises(ValueError,match="Birim"):
        usda.import_usda(tmp_path)


def test_partial(tmp_path):
    with catalog(tmp_path) as db:
        db.execute("INSERT INTO sources VALUES(1,?,?,'CC0',NULL)",usda.SOURCE)
    with pytest.raises(ValueError,match="sayısı"):
        usda.import_usda(tmp_path)
