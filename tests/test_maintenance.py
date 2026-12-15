import ast
from contextlib import closing
from decimal import Decimal as D
from pathlib import Path
import sqlite3

import pytest
from pydantic import HttpUrl

from app.database import migrations
from app.database.catalog import catalog
from app.database import batch_cards, card_matches, recipes
from app.engine.batch import standard
from app.engine.energy import compare
from app.engine.minerals import references
from app.references import SOURCES, LINKS, reference_url
from app.services.case_view import example


def test_registry():
    assert not SOURCES.keys() & LINKS.keys()
    for key in set(SOURCES) | set(LINKS):
        assert HttpUrl(reference_url(key)).scheme == "https"
    for path in Path("app").rglob("*.py"):
        if path.name != "references.py":
            assert "https://" not in path.read_text(encoding="utf8"), path


def test_no_ui_dependencies():
    for folder in ("app/clinical", "app/engine", "app/database"):
        for path in Path(folder).glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    assert not (node.module or "").startswith("app.services"), path
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    assert node.func.id not in ("input", "print"), path


@pytest.mark.parametrize("full", [False, True])
def test_upgrade_preserves_original_and_backup(tmp_path, full):
    source = tmp_path / "foods.sqlite3"
    backup = tmp_path / "saved.sqlite3"
    output = tmp_path / "new"
    output.mkdir()
    target = output / "foods.sqlite3"
    with catalog(tmp_path) as db:
        db.execute("INSERT INTO sources VALUES(1,'Test','1','demo',NULL)")
        db.execute("INSERT INTO foods VALUES(1,1,'a','Test','raw')")
        if full:
            card_matches.setup(db)
            recipes.setup(db)
            batch_cards.save(db, standard(1))
            recipes.save(db, recipes.Recipe("Test", ((1, D(30)),), D(25), 1))
    original = source.read_bytes()
    migrations.migrate_v1_to_v2(source, backup, target)
    assert source.read_bytes() == original
    with closing(sqlite3.connect(backup)) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (1,)
        assert db.execute("SELECT name FROM foods").fetchone() == ("Test",)
    with catalog(output) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (2,)
        assert {"recipes", "recipe_items", "card_profiles", "card_matches", "batch_cards"} <= migrations._tables(db)
        if full:
            assert batch_cards.load(db, 1) == standard(1)
            assert recipes.load(db, 1).final == 25
    with pytest.raises(FileExistsError):
        migrations.migrate_v1_to_v2(source, backup, target)
    with pytest.raises(ValueError):
        migrations.migrate_v1_to_v2(target, tmp_path/"b", tmp_path/"c")


def test_migration_rollback(tmp_path):
    with catalog(tmp_path) as db:
        db.execute("CREATE TABLE recipes(broken TEXT)")
    source = tmp_path / "foods.sqlite3"
    target = tmp_path / "next.sqlite3"
    with pytest.raises(ValueError, match="Uyumsuz"):
        migrations.migrate_v1_to_v2(source, tmp_path/"backup", target)
    with closing(sqlite3.connect(target)) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (1,)
        assert "batch_cards" not in migrations._tables(db)


def test_wrong_identity_and_path(tmp_path):
    with catalog(tmp_path, True):
        pass
    src = tmp_path/"practice.sqlite3"
    with pytest.raises(ValueError):
        migrations.migrate_v1_to_v2(src, src, tmp_path/"out")
    with pytest.raises(ValueError):
        migrations.migrate_v1_to_v2(src, tmp_path/"backup", tmp_path/"out")
    assert not (tmp_path/"backup").exists()


@pytest.mark.parametrize("age,sex,stage,expected", [
    (19,"male","adult",(1500,3400,1000,400,700,8,11)),
    (31,"female","adult",(1500,2600,1000,320,700,18,8)),
    (51,"female","adult",(1500,2600,1200,320,700,8,8)),
    (71,"male","adult",(1500,3400,1200,420,700,8,11)),
    (30,"female","pregnant",(1500,2900,1000,350,700,27,11)),
    (31,"female","lactating",(1500,2800,1000,320,700,9,12)),
])
def test_dri_vectors(age, sex, stage, expected):
    assert tuple(x.amount for x in references(age, sex, stage)) == expected


def test_independent_energy_vector():
    case = example().correct(age=40, gender="female", weight_kg=70, height_cm=165)
    assert {r.source: r.kcal for r in compare(case, 50)[0]} == {
        "msj90": D("1370.25"), "hb84": D("1432.853"), "who85": 1438,
        "fao04": D("1414.42"), "henry05": D("1389.3"), "cunn80": 1600,
    }


def test_incomplete_v2_rejected(tmp_path):
    with catalog(tmp_path) as db:
        db.execute("PRAGMA user_version=2")
    with pytest.raises(ValueError, match="Uyumsuz"):
        with catalog(tmp_path):
            pass


def test_decimal_contributions():
    from app.engine.nutrient_totals import contribution
    assert contribution(0.1, 0.2) == D("0.0002")
    assert contribution(0, 1) == 0
    assert contribution(None, 1) is None
    for invalid in (-1, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            contribution(invalid, 1)
        with pytest.raises(ValueError):
            contribution(1, invalid)
