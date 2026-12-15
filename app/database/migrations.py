"""Explicit, offline schema upgrades. Never replace or modify the source catalog."""
from contextlib import closing
from pathlib import Path
import sqlite3

from app.database.catalog import IDS, SCHEMA, check
from app.database.card_matches import setup as setup_profiles
from app.database.recipes import setup as setup_recipes


def _tables(db):
    return {name for name, in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )}


def _counts(db):
    return {name: db.execute('SELECT count(*) FROM "' + name.replace('"', '""') + '"').fetchone()[0]
            for name in _tables(db)}


def _validate(db, version):
    if db.execute("PRAGMA application_id").fetchone() != (IDS[False],):
        raise ValueError("NutriCore besin kataloğu gerekli.")
    if db.execute("PRAGMA user_version").fetchone() != (version,):
        raise ValueError("Şema sürümü uyuşmuyor.")
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("Katalog bütünlüğü doğrulanamadı.")
    check(db)


def _complete_schema(db):
    setup_recipes(db)
    setup_profiles(db)


def verify_schema(db):
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.executescript(SCHEMA.read_text(encoding="utf-8"))
        _complete_schema(reference)
        for name in _tables(reference):
            for pragma in ("table_info", "foreign_key_list"):
                sql = f'PRAGMA {pragma}("{name}")'
                if db.execute(sql).fetchall() != reference.execute(sql).fetchall():
                    raise ValueError(f"Uyumsuz tablo veya dizin: {name}")
    db.execute("SELECT * FROM composition LIMIT 0")


def _copy(source, target):
    # Exclusive creation prevents overwriting a catalog, backup or symlink.
    with target.open("xb"):
        pass
    with closing(sqlite3.connect(target)) as dest:
        source.backup(dest)
        _validate(dest, 1)


def migrate_v1_to_v2(source, backup, output):
    """Produce a verified v1 backup and separate v2 file. Caller selects fresh paths."""
    source, backup, output = map(Path, (source, backup, output))
    if not source.is_file():
        raise FileNotFoundError(source)
    if len({p.resolve() for p in (source, backup, output)}) != 3:
        raise ValueError("Kaynak, yedek ve çıktı farklı olmalı.")
    for path in (backup, output):
        if path.exists():
            raise FileExistsError(path)
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as original:
        _validate(original, 1)
        _copy(original, backup)
    with closing(sqlite3.connect(backup.resolve().as_uri() + "?mode=ro", uri=True)) as saved:
        before = _counts(saved)
        _copy(saved, output)
    with closing(sqlite3.connect(output)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        _complete_schema(db)
        verify_schema(db)
        after = _counts(db)
        if any(after.get(name) != count for name, count in before.items()):
            raise ValueError("Kayıt sayıları değişti.")
        _validate(db, 1)
        db.execute("PRAGMA user_version=2")
    with closing(sqlite3.connect(output.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        _validate(db, 2)
    return output
