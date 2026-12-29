"""Offline, transactional activation of an already validated client file."""
from dataclasses import dataclass
from pathlib import Path

from app.database import client_migrations as migration
from app.database.client_schema import WORKSPACE, check_schema, connection, create_tables, verify_contents


class SwitchError(ValueError):
    """A fixed message safe for the maintenance console."""


def recover_interrupted(active, backup):
    """Let SQLite handle a leftover rollback journal, never unlink it manually."""
    active = Path(active)
    if active.name.lower() != "clients.sqlite3" or active.is_symlink() or active.stat().st_nlink != 1:
        raise SwitchError("Tekil bir etkin clients.sqlite3 dosyası gerekli.")
    journal = active.with_name(active.name + "-journal")
    if journal.is_symlink() or not journal.is_file() or journal.stat().st_nlink != 1:
        raise SwitchError("Geçişe ait SQLite işlem günlüğü bulunamadı.")
    for suffix in ("-wal", "-shm"):
        path = active.with_name(active.name + suffix)
        if path.exists() or path.is_symlink():
            raise SwitchError("WAL veya SHM bulunan konumda bu işlem kullanılamaz.")
    backup, = migration._paths(backup)
    if active.samefile(backup):
        raise SwitchError("Ayrı bir işlem öncesi yedeği seç.")
    with connection(backup) as saved:
        version = check_schema(saved)
        original = verify_contents(saved, version)
        with connection(active, writable=True) as db:
            if db.execute("PRAGMA journal_mode").fetchone() != ("delete",):
                raise SwitchError("SQLite günlük modu uyumsuz.")
            if check_schema(db) != version or verify_contents(db, version) != original:
                raise SwitchError("Etkin içerik işlem öncesi yedekle eşleşmiyor. Dosyaları koru.")
            # A no-op transaction alone can leave a non-hot journal behind.
            db.execute(f"PRAGMA user_version={version}")


@dataclass(frozen=True)
class Preview:
    current: int
    target: int
    clients: int
    revisions: int
    workspace: int
    target_clients: int
    target_revisions: int
    newer: bool


def _compare(current, candidate, rollback):
    (legacy, old), (modern, data) = (candidate, current) if rollback else (current, candidate)
    if legacy not in (1, 2) or modern != 3:
        raise SwitchError("Etkinleştirme v1 veya v2 dosyasından v3'e, geri dönüş v3'ten v1 veya v2'ye yapılır.")
    cases, records = data
    for key, rows in old.items():
        prefix = cases.get(key, [])[:len(rows)]
        if legacy == 1:
            prefix = [(None, case) for _, case in prefix]
        if prefix != rows:
            raise SwitchError("Danışan kimlikleri veya vaka geçmişi uyuşmuyor.")
    before = (len(old), sum(map(len, old.values())))
    after = (len(cases), sum(map(len, cases.values())))
    work = sum(map(len, records.values()))
    newer = before != after or work > 0
    if newer and (not rollback or not old):
        raise SwitchError("Geçiş dosyası güncel kayıtlarla eşleşmiyor. Yeni bir kopya hazırla.")
    if rollback:
        before, after = after, before
    return Preview(current[0], candidate[0], *before, work, *after, newer)


def _transfer(db, source, current, target):
    # The caller holds the write transaction. Copy encrypted bytes in insertion order.
    if current == 2:
        # The v2 case schema and revision identifiers already match the v3 candidate.
        db.execute(WORKSPACE)
        return
    if current == 1:
        db.execute("DROP TABLE records")
    else:
        db.execute("DROP TABLE workspace_records")
        db.execute("DROP TABLE case_revisions")
        db.execute("DROP TABLE clients")
    create_tables(db, target)
    if target == 1:
        db.executemany("INSERT INTO records VALUES(?,?)",
                       source.execute("SELECT id,payload FROM records ORDER BY rowid"))
    else:
        db.executemany("INSERT INTO clients VALUES(?)",
                       source.execute("SELECT id FROM clients ORDER BY rowid"))
        db.executemany("INSERT INTO case_revisions VALUES(?,?,?,?)", source.execute(
            "SELECT id,client_id,revision,payload FROM case_revisions ORDER BY rowid"))


def switch(active, candidate, backup, *, rollback=False, apply=False, archive_newer=False):
    active, candidate = Path(active), Path(candidate)
    if active.name.lower() != "clients.sqlite3" or active.is_symlink() or candidate.is_symlink():
        raise SwitchError("Etkin dosya clients.sqlite3 olmalı. Dosya bağlantıları kullanılamaz.")
    active, backup = migration._paths(active, backup)
    candidate, = migration._paths(candidate)
    if active.stat().st_nlink != 1 or active.samefile(candidate):
        raise SwitchError("Etkin dosya tekil olmalı. Ayrı bir aday seç.")
    current = migration._read(active)
    with connection(candidate) as source:
        target = check_schema(source)
        contents = verify_contents(source, target)
        preview = _compare(current, (target, contents), rollback)
        if not apply:
            return preview
        if preview.newer and not archive_newer:
            raise SwitchError("Yeni kayıtlar var. Geri dönüşte bunları yalnız tam v3 yedeğinde tutmak için --archive-newer gerekli.")
        migration.backup_database(active, backup)
        with connection(backup) as saved:
            if check_schema(saved) != current[0] or verify_contents(saved, current[0]) != current[1]:
                raise SwitchError("Yedek başlangıç verileriyle eşleşmiyor. İşlem durduruldu.")
            migration._paths(active)
            with connection(active, writable=True) as db:
                if check_schema(db) != current[0] or verify_contents(db, current[0]) != current[1]:
                    raise SwitchError("Etkin dosya yedeklemeden sonra değişti. Geçiş durduruldu.")
                _transfer(db, source, current[0], target)
                if verify_contents(db, target) != contents:
                    raise SwitchError("Aktarım doğrulanamadı. İşlem geri alındı.")
                db.execute(f"PRAGMA user_version={target}")
                if check_schema(db) != target:
                    raise SwitchError("Şema doğrulanamadı. İşlem geri alındı.")
    return preview
