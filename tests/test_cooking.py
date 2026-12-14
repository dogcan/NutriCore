from dataclasses import replace
from decimal import Decimal as D
import pytest
from app.database.catalog import catalog
from app.database.usda import import_usda
from app.database.extended import extend
from app.database.recipes import soup
from app.engine.cooking import METHODS, FACTORS, CODES, compare, options
from app.services.cooking import cooking_menu

DEMO = ["0502", "3776", "3456", "0", "0", "0"]


@pytest.fixture(scope="module")
def root(tmp_path_factory):
    path = tmp_path_factory.mktemp("cooking")
    import_usda(path)
    extend(path)
    return path


@pytest.mark.parametrize("key", METHODS)
def test_factor_range(key):
    assert list(FACTORS[key]) == CODES
    assert all(0 <= pct <= 100 for pct in FACTORS[key].values())


def test_groups():
    assert not options("171534")
    assert FACTORS["0502"]["folate"] == 65
    assert FACTORS["0522"]["folate"] == 50
    assert FACTORS["0501"]["k"] == 75


def test_density(root):
    with catalog(root) as db:
        r = soup(db)
        rows = list(compare(db, r, DEMO))
        alt = list(compare(db, replace(r, final=D(1500)), DEMO))
        assert len(rows) == 13
        for (_, _, vals, _, _), other in zip(rows, alt):
            assert vals[0] == other[2][0]
            assert vals[2] == other[2][2]
            assert vals[1] < other[2][1]
        assert rows[4][2][0] == D("1485.8")
        assert rows[7][2][0] == D("16.13")
        assert rows[-1][2][0] == D("651.01")


@pytest.mark.parametrize("key", ["3456", "bogus", ""])
def test_invalid_method(root, key):
    with catalog(root) as db, pytest.raises(ValueError):
        list(compare(db, soup(db), [key, *DEMO[1:]]))


def test_unknown(root):
    with catalog(root) as db:
        for _, before, after, gaps, unknown in compare(db, soup(db), ["?", *DEMO[1:]]):
            assert before and after is None and not gaps and unknown == [1]


def test_demo(root, monkeypatch, capsys):
    monkeypatch.setattr("app.database.catalog.ROOT", root)
    cooking_menu(lambda *_: "1")
    assert "108.5017" in capsys.readouterr().out
