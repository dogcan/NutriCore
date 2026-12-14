from decimal import Decimal as D
from pathlib import Path
import pytest
from app.database.filters import compare,read_foods,filters,search,matches,density,number
from app.database.turkish import install
from app.database.catalog import catalog
from app.database.usda import import_usda
from app.services.case_view import run


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    root=tmp_path_factory.mktemp("filters")
    import_usda(root)
    with catalog(root) as db:
        data=read_foods(db,install(db))
    return root,data


def test_sql(dataset):
    root,data=dataset
    limits=filters("energy - 200; protein 15 -; fat - 10; na - 150; k - 300",data["171534"])
    hits=search(data,limits,"-protein")
    with catalog(root) as db:
        sql=(Path(__file__).resolve().parents[1]/"docs/sql_04.sql").read_text(encoding="utf-8")
        assert [r["id"] for r in hits]==[r[0] for r in db.execute(sql)]
    assert len(hits)==338 and len(data)==7793


@pytest.mark.parametrize("bad",["na - -","na 10 1","na 1","na -1 5","na 0 5;na 0 3","xyz 0 1","na NaN 1","na 0 inf"])
def test_invalid(bad):
    with pytest.raises(ValueError):
        filters(bad,{"na"})


@pytest.mark.parametrize("n,ok",[(None,False),(0,True),(150,True),(151,False)])
def test_bound(n,ok):
    assert matches({"na":n},filters("na 0 150",{"na"}))==ok


@pytest.mark.parametrize("k",["protein100","fiber100","na_pro","p_pro"])
def test_zero(k):
    assert density({"energy":0,"protein":0,"fiber":0,"p":0,"na":0})[k] is None
    assert density({})[k] is None


def test_real(dataset):
    _,data=dataset
    ids="171534 171496 175168".split()
    keys=["protein","energy","protein100","carb_available","na_pro"]
    v=compare(data,ids,"150,0",keys)
    assert v["protein"]==list(map(D,["45.81","45.195","33.15"]))
    assert v["energy"]==[226.5,220.5,309]
    assert v["carb_available"]==[None]*3
    assert v["protein100"]==compare(data,ids,100,keys)["protein100"]
    assert len(search(data,{},"na","",True))==171
    assert len(search(data,{},"na","somon",True))==4
    assert not search(data,{"carb_available":(0,None)},"protein")


@pytest.mark.parametrize("ids,g",[(["171534"],100),(["171534","171534"],100),(["171534","bad"],100),(["171534","171496"],0)])
def test_invalid_comparison(dataset,ids,g):
    with pytest.raises(ValueError):
        compare(dataset[1],ids,g,["na"])


def test_menu(dataset,monkeypatch,capsys):
    monkeypatch.setattr("app.database.catalog.ROOT",dataset[0])
    it=iter(["25","1","somon","e","protein 10 -; na - 150","na","2","171534 171496 175168","150","","0"])
    monkeypatch.setattr("builtins.input",lambda _:next(it))
    run()
    out=capsys.readouterr().out
    assert "45.81" in out and "Atlantik somonu" in out
