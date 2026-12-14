from decimal import Decimal as D
from app.database.catalog import catalog
from app.database.usda import import_usda
from app.database.extended import extend
from app.database.card_matches import Match, build, setup, save_profile
from app.database.batch_cards import save
from app.engine.batch import standard
from app.engine.balance import balance
from app.engine.integrated import prepare
from app.services.integrated_view import integrated_menu
import pytest

METHODS = ["0502"]+["0"]*6
CARD = standard(1)
MATCHES = [Match(f,"yaklaşık",D(60) if i==4 else None) for i,f in enumerate(
    ["172420","169761","171413","170459","167746","173468"])]


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    path = tmp_path_factory.mktemp("balance")
    import_usda(path)
    extend(path)
    with catalog(path) as db:
        setup(db)
        save_profile(db,save(db,CARD),"Test",MATCHES)
    return path


def recipe(db,final=275):
    return prepare(db,build(db,CARD,MATCHES),250,final)


@pytest.mark.parametrize("oil,kcal",[(5,"141.25"),(3,"123.57"),(0,"97.05"),("4,5","136.83")])
def test_energy(root,oil,kcal):
    with catalog(root) as db:
        b = balance(db,recipe(db),METHODS,{3:oil})
        rows = {r[0]:r for r in b.rows}
        assert rows["energy"][3].amount==D("141.25")
        assert rows["energy"][5].amount==D(kcal)
        assert rows["energy"][6].amount==D(kcal)*100/275
        assert rows["protein"][5].amount==D("5.8235")
        assert rows["fat"][5].amount==D("0.3295")+b.oil_kept
        assert b.evaporation==D("20.5")+b.oil_kept
        assert rows["water"][5].amount==D("269.221")-b.evaporation
        assert rows["folate"][5].amount==D("65.82")
        assert rows["carb_available"][5].amount is None
        assert rows["leu"][5].amount is None
        assert rows["leu"][3].gaps==(5,7)
        assert rows["energy"][5].size==(6 if oil==0 else 7)


@pytest.mark.parametrize("oil",[{}, {3:-1},{3:6},{1:5},{3:"NaN"},{3:""},{3:1,4:2}])
def test_invalid(root,oil):
    with catalog(root) as db,pytest.raises(ValueError):
        balance(db,recipe(db),METHODS,oil)


@pytest.mark.parametrize("m",["0501","?","3456"])
def test_method(root,m):
    with catalog(root) as db,pytest.raises(ValueError):
        balance(db,recipe(db),[m]+METHODS[1:],{3:5})


@pytest.mark.parametrize("final",[300,10])
def test_mass(root,final):
    with catalog(root) as db,pytest.raises(ValueError):
        balance(db,recipe(db,final),METHODS,{3:0})


def test_cli(root,monkeypatch,capsys):
    monkeypatch.setattr("app.database.catalog.ROOT",root)
    answers = iter(["1","250","275","3","e","0502","5","1"])
    integrated_menu(lambda *_:next(answers))
    out = capsys.readouterr().out
    assert "51.3636" in out and "243.7210" in out and "65.8200" in out
