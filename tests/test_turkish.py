import pytest
from pathlib import Path
from app.database.usda import import_usda
from app.database.catalog import catalog,check,totals
from app.database.turkish import install,find
from app.services.case_view import run


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    folder=tmp_path_factory.mktemp("tr")
    import_usda(folder)
    return folder


@pytest.fixture(scope="module")
def records(root):
    with catalog(root) as db:
        return install(db)


@pytest.mark.parametrize("q,n",[("TAVUK GÖĞSÜ",33),("tavuk gogsu",33),("göğüs tavuk",33),
    ("tavuk ızgara",2),("tavuk cig",3),("hiyar",1),("ıspanak",1),("ISPANAK",1),
    ("YOGURT",4),("yumurta beyazi",1),("nohut",5),("171534",1),("bulgur",2),
    ("zeytin yagi",1),("yokxyz",0)])
def test_queries(records,q,n):
    assert len(find(records,q))==n


@pytest.mark.parametrize("group,n",[("s",9),("m",7),("h",17),("g",0)])
def test_groups(records,group,n):
    assert len(find(records,"tavuk",group))==n


def test_grams(records,root):
    hit,=find(records,"ızgara derisiz","s")
    assert hit["fdc"]=="171534"
    with catalog(root) as db:
        n,_=totals(db,[(hit["id"],150)],"protein")
        assert str(n.normalize())=="45.81"
        assert totals(db,[(hit["id"],150)],"carb_available")== (None,[hit["id"]])


def test_repeat(records,root):
    with catalog(root) as db:
        assert len(records)==171
        n=db.execute("SELECT count(*) FROM aliases").fetchone()
        db.execute("UPDATE aliases SET verified=1 WHERE alias=?",(records[0]["label"],))
        assert install(db)[0]["verified"]
        assert n==db.execute("SELECT count(*) FROM aliases").fetchone()
        assert check(db)==(7793,14,99136)
        sql=(Path(__file__).resolve().parents[1]/"docs/sql_03.sql").read_text(encoding="utf-8")
        assert len(db.execute(sql).fetchall())==33


def test_empty(tmp_path):
    with catalog(tmp_path) as db,pytest.raises(ValueError):
        install(db)


def test_mismatch(root):
    with pytest.raises(ValueError),catalog(root) as db:
        db.execute("UPDATE foods SET name='bad' WHERE external_id='171534'")
        install(db)


def test_menu(root,monkeypatch,capsys):
    monkeypatch.setattr("app.database.catalog.ROOT",root)
    it=iter(["24","tavuk gogsu","s","171534","150","","0"])
    monkeypatch.setattr("builtins.input",lambda _:next(it))
    run()
    text=capsys.readouterr().out
    assert "45.81 g" in text and "226.50 kcal" in text
