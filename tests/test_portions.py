import pytest
from decimal import Decimal as D
from pathlib import Path
from app.database.portions import ingest,measures,food,multiply,edible,add_local,nutrients
from app.database.catalog import catalog
from app.database.usda import import_usda
from app.database.extended import extend
from app.services.case_view import run


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    folder=tmp_path_factory.mktemp("portions")
    import_usda(folder)
    extend(folder)
    assert ingest(folder)==14431
    return folder


@pytest.mark.parametrize("raw,w",[("1/2",25),("1/4",12.5),("3/4",37.5),("1,5",75),("2",100),("½",25)])
def test_fraction(raw,w):
    assert multiply(50,raw)==w


@pytest.mark.parametrize("raw",["0","-1","NaN","inf","1/0","1/3","",3000])
def test_bad(raw):
    with pytest.raises(ValueError):
        multiply(50,raw)


@pytest.mark.parametrize("g,w",[(0,0),(100,100),(90,100),(100,-1)])
def test_waste(g,w):
    with pytest.raises(ValueError):
        edible(g,w)


def test_net():
    assert edible("120,5","20,5")==100


@pytest.mark.parametrize("key,identifier,grams",[("171287","88374",50),("171534","88942",85),
    ("171413","88667",13.5),("171688","89193",182),("172688","91108",32)])
def test_measures(root,key,identifier,grams):
    with catalog(root) as db:
        options=measures(db,food(db,key)[0])
        assert any(identifier in label and g==grams for label,g in options)


def test_user_measure(root):
    with catalog(root) as db:
        fid=food(db,"170567")[0]
        add_local(db,fid,"Avuç A",22)
    assert ingest(root)==0
    with catalog(root) as db:
        assert ("Kişisel • Avuç A",22) in measures(db,fid)
        assert not any("Avuç A" in v[0] for v in measures(db,food(db,"171287")[0]))
        with pytest.raises(ValueError):
            add_local(db,fid,"Avuç A",20)
        assert len(db.execute((Path(__file__).resolve().parents[1]/"docs/sql_06.sql").read_text(encoding="utf8")).fetchall())>10


def test_all(root):
    with catalog(root) as db:
        r={name:v for name,unit,v in nutrients(db,food(db,"171287")[0],100)}
        assert len(r)==81 and r["Enerji"]==143 and r["Protein"]==D("12.56")
        assert r["Kullanılabilir karbonhidrat"] is None


def test_menu(root,monkeypatch,capsys):
    monkeypatch.setattr("app.database.catalog.ROOT",root)
    it=iter(["27","2","","1","2","","0"])
    monkeypatch.setattr("builtins.input",lambda _:next(it))
    run()
    out=capsys.readouterr().out
    assert "100 g" in out and "143 kcal" in out and "12.56 g" in out


def test_no_source(tmp_path):
    with pytest.raises(ValueError):
        ingest(tmp_path)
