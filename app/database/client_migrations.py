"""Offline copies only. No command replaces the active database."""
from contextlib import closing
from pathlib import Path
import sqlite3

from app.database.client_schema import (
    append_revision, check_schema, connection, create_tables, verify_contents,
)


def _paths(source, *targets):
    source = Path(source).resolve(strict=True)
    targets = [Path(p).absolute() for p in targets]
    if not source.is_file():
        raise ValueError("Kaynak bir dosya olmalı.")
    if len({source, *(p.resolve() for p in targets)}) != 1 + len(targets):
        raise ValueError("Kaynak ve hedef yolları ayrı olmalı.")
    for path in (source, *targets):
        if path.name.lower().endswith(("-wal", "-shm", "-journal")):
            raise ValueError("SQLite yardımcı dosyası seçilemez.")
        for suffix in ("-journal", "-wal", "-shm"):
            sidecar = path.with_name(path.name + suffix)
            if sidecar.exists() or sidecar.is_symlink():
                raise ValueError("Yardımcı dosya bulundu. Çevrimdışı temiz bir konum kullan.")
    for path in targets:
        if path.exists() or path.is_symlink():
            raise FileExistsError(path)
    return source, *targets


def _read(path):
    with connection(path) as db:
        version = check_schema(db)
        return version, verify_contents(db, version)


def verify(path):
    source, = _paths(path)
    version, entries = _read(source)
    if version == 3:
        entries = entries[0]
    return version, len(entries), sum(map(len, entries.values()))


def _copy(source, target, *, expected_version=None):
    with connection(source) as db:
        version = check_schema(db)
        if expected_version is not None and version != expected_version:
            raise ValueError(f"Geçiş için v{expected_version} danışan dosyası gerekli.")
        entries = verify_contents(db, version)
        with target.open("xb"):
            pass
        with closing(sqlite3.connect(target)) as dest:
            db.backup(dest)
    if _read(target) != (version, entries):
        raise ValueError("Kopya kaynakla eşleşmiyor.")
    return entries


def backup_database(source, backup):
    source, backup = _paths(source, backup)
    _copy(source, backup)
    return backup


def restore_database(backup, output):
    """Recover the exact schema and revision history into an unused path."""
    return backup_database(backup, output)


def migrate_v1_to_v2(source, backup, output):
    source, backup, output = _paths(source, backup, output)
    original = _copy(source, backup, expected_version=1)
    version, saved = _read(backup)
    if version != 1 or saved != original:
        raise ValueError("Geçiş yedeği değişti.")
    with output.open("xb"):
        pass
    expected = {}
    with connection(output, writable=True) as db:
        create_tables(db, 2)
        for key, revisions in saved.items():
            case = revisions[0][1]
            db.execute("INSERT INTO clients(id) VALUES(?)", (key,))
            token = append_revision(db, key, 1, case)
            expected[key] = [(token, case)]
        if verify_contents(db, 2) != expected:
            raise ValueError("Aktarılan kayıtlar kaynakla eşleşmiyor.")
        db.execute("PRAGMA user_version=2")
        check_schema(db)
    if _read(output) != (2, expected):
        raise ValueError("Geçiş çıktısı doğrulanamadı.")
    return output


def migrate_v2_to_v3(source, backup, output):
    from app.database.client_schema import WORKSPACE

    source, backup, output = _paths(source, backup, output)
    original = _copy(source, backup, expected_version=2)
    if _copy(backup, output, expected_version=2) != original:
        raise ValueError("Geçiş yedeği değişti.")
    expected = original, {key: [] for key in original}
    with connection(output, writable=True) as db:
        db.execute(WORKSPACE)
        if verify_contents(db, 3) != expected:
            raise ValueError("Vaka geçmişi değişti.")
        db.execute("PRAGMA user_version=3")
        check_schema(db)
    if _read(output) != (3, expected):
        raise ValueError("V3 çıktısı doğrulanamadı.")
    return output
