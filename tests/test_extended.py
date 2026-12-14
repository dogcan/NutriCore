from pathlib import Path
from decimal import Decimal as D
import pytest
from app.database import extended
from app.database.catalog import catalog,check
from app.database.usda import import_usda
from app.database.turkish import install
from app.database.filters import density,compare,read_foods,search
from app.services.extended_view import sports


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    root=tmp_path_factory.mktemp("ext")
    import_usda(root)
    with catalog(root) as db:
        install(db)
        db.execute("UPDATE aliases SET verified=1 WHERE language='tr'")
    assert extended.extend(root)
    return root


def test_repeat(root):
    assert not extended.extend(root)
    assert not import_usda(root)
    with catalog(root) as db:
        assert check(db)==(7793,81,428539)
        assert all(row["verified"] for row in install(db))


@pytest.mark.parametrize("key,unit",[("vit_a","µg"),("vit_d","µg"),("b12","µg"),("se","µg"),
    ("vit_c","mg"),("chol","mg"),("leu","g"),("ala","g"),("la","g"),("aa","g")])
def test_units(root,key,unit):
    with catalog(root) as db:
        assert db.execute("SELECT unit FROM nutrients WHERE code=?",(key,)).fetchone()==(unit,)


@pytest.mark.parametrize("missing",["ile","val","leu"])
def test_incomplete(missing):
    row={"ile":1,"leu":2,"val":3}
    del row[missing]
    assert density(row).get("bcaa") is None


def test_zero():
    r=density(dict(protein=0,leu=0,ile=0,val=0,epa=0))
    assert r["bcaa"]==0 and r["leu_pro"] is None and r.get("epa_dha") is None


def test_comparison(root):
    with catalog(root) as db:
        rows=read_foods(db,install(db))
        ids=["171534","171496","175168"]
        v=compare(rows,ids,150,["bcaa","leu_pro","epa_dha"])
        assert v["bcaa"]==list(map(D,["8.409","5.256","5.9295"]))
        assert v["epa_dha"][2]==D("3.2205")
        assert compare(rows,ids,100,["leu_pro"])["leu_pro"]==v["leu_pro"]
        assert search(rows,{"bcaa":(D("5"),None)},"-bcaa","171534")
        sql=(Path(__file__).resolve().parents[1]/"docs/sql_05.sql").read_text(encoding="utf8")
        for r in db.execute(sql):
            assert D(str(r[3]))==v["bcaa"][ids.index(r[0])]


def test_summary(root,capsys):
    with catalog(root) as db:
        sports(db,"171534","150")
    text=capsys.readouterr().out
    assert "8.409 g" in text and "3.7905 g" in text and "82.744" in text


def test_rollback(tmp_path,monkeypatch):
    import_usda(tmp_path)
    def interrupt(*a):
        raise ValueError("stop")
    monkeypatch.setattr(extended,"insert_values",interrupt)
    with pytest.raises(ValueError,match="stop"):
        extended.extend(tmp_path)
    with catalog(tmp_path) as db:
        assert check(db)==(7793,14,99136)


def test_empty(tmp_path):
    with pytest.raises(ValueError,match="23"):
        extended.extend(tmp_path)
