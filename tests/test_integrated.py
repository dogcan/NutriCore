from decimal import Decimal as D
from dataclasses import replace
import pytest
from app.database.catalog import catalog
from app.database.batch_cards import save
from app.database.card_matches import Match, build, setup, save_profile
from app.database.extended import extend
from app.database.usda import import_usda
from app.engine.batch import standard
from app.engine.integrated import integrated, prepare, total
from app.services.integrated_view import fmt, integrated_menu
from app.services.match_view import choose

CARD = standard(1)
MATCHES = [Match(f,"yaklaşık",D(60) if i==4 else None) for i,f in enumerate(
    ["172420","169761","171413","170459","167746","173468"])]


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    path = tmp_path_factory.mktemp("integrated")
    import_usda(path)
    extend(path)
    with catalog(path) as db:
        setup(db)
        save_profile(db,save(db,CARD),"Örnek",MATCHES)
    return path


def test_baseline(root):
    with catalog(root) as db:
        base = build(db,CARD,MATCHES)
        rows = {k:(a,b,c,d) for k,_,_,a,b,c,d in integrated(db,base,["0"]*6)}
        assert rows["energy"][0].amount == D("141.25")
        assert rows["leu"][0].gaps == (5,)
        assert rows["leu"][0].amount > 0
        assert rows["carb_available"][0].amount is None
        assert fmt(rows["leu"][0]).startswith("≥")


def test_yield(root):
    with catalog(root) as db:
        base = build(db,CARD,MATCHES)
        r = prepare(db,base,250,275)
        assert r.raw == D("300.5")
        rows = {x[0]:x for x in integrated(db,r,["0"]*7)}
        assert rows["energy"][5].amount == D("141.25")
        assert rows["energy"][6].amount == D("14125")/275
        assert rows["water"][5].amount is None
        with pytest.raises(ValueError):
            prepare(db,replace(r,final=r.raw),1,275)


def test_retention(root):
    with catalog(root) as db:
        r = prepare(db,build(db,CARD,MATCHES),250,275)
        methods = ["0502"]+["0"]*6
        rows = {x[0]:x for x in integrated(db,r,methods)}
        assert rows["energy"][5].amount is None
        assert rows["folate"][5].amount < rows["folate"][3].amount
        assert rows["folate"][5].amount == rows["folate"][3].amount - D("479")*20/100*D("0.35")
        methods[1] = "?"
        assert next(x for x in integrated(db,r,methods) if x[0]=="na")[5].gaps == (2,)


@pytest.mark.parametrize("final",[0,-1,301,"NaN","Infinity"])
def test_final(root,final):
    with catalog(root) as db,pytest.raises(ValueError):
        prepare(db,build(db,CARD,MATCHES),250,final)


@pytest.mark.parametrize("m",[[],["3456"]*6,["xxx"]*6,["0"]*7])
def test_bad_method(root,m):
    with catalog(root) as db,pytest.raises(ValueError):
        list(integrated(db,build(db,CARD,MATCHES),m))


def test_missing():
    assert fmt(total([None,None]))=="—"
    assert fmt(total([D("0.12349"),None]))=="≥0.1234"
    assert total([D(0),None]).coverage==50
    assert fmt(total([D(0)]))=="0.0000"


def test_preview(root,capsys):
    answers = iter(["1","1","h","1","60","e","1"])
    with catalog(root) as db:
        m = choose(db,lambda *_:next(answers),CARD.lines[4])
        assert m.each==60
        assert "15.00 g" in capsys.readouterr().out


def test_cli(root,monkeypatch,capsys):
    monkeypatch.setattr("app.database.catalog.ROOT",root)
    answers = iter(["1","250","275","1","1"])
    integrated_menu(lambda *_:next(answers))
    out = capsys.readouterr().out
    assert "141.2500" in out and "51.3636" in out
