"""Only synthetic records under pytest's temporary root."""
import sqlite3
from uuid import uuid4

import pytest

from app.database import catalog, clients, client_migrations as migration, client_schema as schema
from app.models.case import Session
from app.services.case_view import example
from app.services.client_maintenance import main
from app.services.client_view import client_menu
from app.services.desktop import respond


@pytest.fixture
def paths(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    folder = tmp_path / "yeni #1"
    folder.mkdir()
    return tmp_path / "clients.sqlite3", tmp_path / "original.backup", folder / "clients.sqlite3"


@pytest.fixture
def migrated(paths, monkeypatch):
    key = clients.save(example())
    migration.migrate_v1_to_v2(*paths)
    monkeypatch.setattr(catalog, "ROOT", paths[2].parent)
    return key


def menu(session, *values):
    answers = iter(values)
    client_menu(lambda *_: next(answers), session)


@pytest.mark.windows_profile
def test_transfer_and_rollback(paths, tmp_path, monkeypatch):
    source, backup, output = paths
    a = clients.save(example())
    b = clients.save(example().correct(weight_kg=80))
    original = source.read_bytes()
    rows = clients.records()
    assert migration.migrate_v1_to_v2(*paths) == output
    assert source.read_bytes() == original
    assert migration.verify(backup) == (1, 2, 2)
    assert migration.verify(output) == (2, 2, 2)
    monkeypatch.setattr(catalog, "ROOT", output.parent)
    assert clients.records() == rows
    assert [key for key, _ in rows] == [b, a]
    for path in paths:
        assert example().name.encode() not in path.read_bytes()
    restored = tmp_path / "restored"
    restored.mkdir()
    rollback = migration.restore_database(backup, restored / "clients.sqlite3")
    assert migration.verify(rollback) == (1, 2, 2)
    monkeypatch.setattr(catalog, "ROOT", restored)
    assert clients.records() == rows


@pytest.mark.windows_profile
def test_empty_v1_and_new_v2_records(paths, monkeypatch):
    clients.remove(clients.save(example()))
    migration.migrate_v1_to_v2(*paths)
    assert migration.verify(paths[2]) == (2, 0, 0)
    monkeypatch.setattr(catalog, "ROOT", paths[2].parent)
    session = Session()
    session.add(example())
    menu(session, "7", "e")
    token = session.workspace.revision_id
    assert token and clients.load_version(session.active, token) == example()
    menu(session, "8", "h")
    assert migration.verify(paths[2]) == (2, 1, 1)


@pytest.mark.parametrize("sql", [
    "PRAGMA application_id=0", "PRAGMA user_version=99", "PRAGMA user_version=2",
    "CREATE TABLE extra(value)", "UPDATE records SET payload=x'FF'",
    "UPDATE records SET id='not-a-uuid'", "UPDATE records SET payload=123",
])
@pytest.mark.windows_profile
def test_invalid_source_never_published(paths, sql):
    clients.save(example())
    with clients.database(writable=True) as db:
        db.execute(sql)
    original = paths[0].read_bytes()
    with pytest.raises(ValueError):
        migration.migrate_v1_to_v2(*paths)
    assert paths[0].read_bytes() == original
    assert not paths[1].exists() and not paths[2].exists()


@pytest.mark.windows_profile
def test_paths_and_no_overwrite(paths):
    clients.save(example())
    source, backup, output = paths
    original = source.read_bytes()
    with pytest.raises(ValueError):
        migration.migrate_v1_to_v2(source, backup, source)
    with pytest.raises(ValueError):
        migration.restore_database(source, str(source) + "-wal")
    output.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        migration.migrate_v1_to_v2(*paths)
    assert not backup.exists()
    with pytest.raises(FileExistsError):
        migration.restore_database(source, output)
    assert output.read_bytes() == b"keep" and source.read_bytes() == original


@pytest.mark.windows_profile
def test_migration_write_failure_rolls_back(paths, monkeypatch):
    clients.save(example())
    clients.save(example())
    original = paths[0].read_bytes()
    insert = migration.append_revision

    def failing(db, *args):
        if db.execute("SELECT COUNT(*) FROM case_revisions").fetchone()[0]:
            raise OSError("simulated write failure")
        return insert(db, *args)

    monkeypatch.setattr(migration, "append_revision", failing)
    with pytest.raises(OSError):
        migration.migrate_v1_to_v2(*paths)
    assert paths[0].read_bytes() == original
    assert migration.verify(paths[1]) == (1, 2, 2)
    with schema.connection(paths[2]) as db:
        assert db.execute("SELECT name FROM sqlite_schema").fetchall() == []


@pytest.mark.windows_profile
def test_conflict_across_interfaces_and_recovery(migrated, paths, tmp_path):
    session = Session()
    menu(session, "2", "1")
    first = session.workspace.revision_id
    form, = respond({"action": "list"})
    assert form["revision"] == first
    form["name"] = "Yeni etiket"
    assert "error" in respond({"action": "update", "form": form})
    result = respond({"action": "update", "form": form, "confirmed": True})
    assert result["id"] == migrated and result["revision"] != first
    assert clients.load_version(migrated, first) == example()
    session.save(session.current.correct(weight_kg=82))
    with pytest.raises(clients.RevisionConflict):
        menu(session, "8", "e")
    assert session.current.patient.weight_kg == 82
    assert session.workspace.revision_id == first
    assert "error" in respond({"action": "update", "form": form, "confirmed": True})
    with pytest.raises(clients.RevisionConflict):
        clients.remove(migrated, expected=first)
    backup = migration.backup_database(paths[2], tmp_path / "v2.backup")
    output = migration.restore_database(backup, tmp_path / "restored.sqlite3")
    assert migration.verify(output) == (2, 1, 2)
    with schema.connection(output) as db:
        assert schema.history(db, migrated) == [
            (first, example()), (result["revision"], example().revise(name="Yeni etiket"))]
    copy = respond({"action": "save", "form": form, "confirmed": True})
    assert copy["id"] != migrated
    assert migration.verify(paths[2]) == (2, 2, 3)


@pytest.mark.windows_profile
def test_single_archive_restores_history_and_preserves_original(migrated, paths):
    session = Session()
    menu(session, "2", "1")
    session.save(example().correct(weight_kg=91))
    menu(session, "8", "e")
    menu(session, "3", "1")
    (archive, case), = clients.backups()
    assert case == session.current and case.name.encode() not in archive.read_bytes()
    menu(session, "9", "1", "e")
    copy, original = clients.entries()
    assert copy[0] != original[0] == migrated
    with clients.database() as db:
        assert [case for _, case in schema.history(db, copy[0])] == [example(), session.current]
    assert copy[1] != original[1]
    menu(session, "5", "1", "e")
    assert migration.verify(paths[2]) == (2, 1, 2)
    archive.write_bytes(b"invalid")
    with pytest.raises(ValueError):
        clients.restore_history(archive)
    assert clients.entries() == [original]


@pytest.mark.windows_profile
def test_old_backup_import(paths, monkeypatch):
    legacy = clients.backup(clients.save(example()))
    migration.migrate_v1_to_v2(*paths)
    monkeypatch.setattr(catalog, "ROOT", paths[2].parent)
    folder = catalog.ROOT / "case_backups"
    folder.mkdir()
    archive = folder / legacy.name
    archive.write_bytes(legacy.read_bytes())
    key = clients.restore_history(archive)
    assert clients.records()[0] == (key, example())


@pytest.mark.windows_profile
def test_foreign_key_and_swapped_payload(migrated, paths, tmp_path):
    other = clients.save(example())
    with pytest.raises(sqlite3.IntegrityError), clients.database(writable=True) as db:
        db.execute("UPDATE case_revisions SET client_id=?", (uuid4().hex,))
    with clients.database(writable=True) as db:
        db.execute("""UPDATE case_revisions SET payload=(
            SELECT payload FROM case_revisions WHERE client_id=?) WHERE client_id=?""",
                   (other, migrated))
    assert clients.records() == [(other, example()), (migrated, None)]
    with pytest.raises(ValueError):
        migration.backup_database(paths[2], tmp_path / "bad.backup")


def test_first_protection_failure_creates_no_file(paths, monkeypatch):
    def unavailable(_):
        raise ValueError("DPAPI")

    monkeypatch.setattr(clients, "protect", unavailable)
    with pytest.raises(ValueError, match="DPAPI"):
        clients.save(example())
    assert not paths[0].exists()


@pytest.mark.windows_profile
def test_failed_protection_leaves_history_intact(migrated, paths, monkeypatch):
    key, token, case = clients.entries()[0]
    protect = schema.protect

    def unavailable(data, *, decrypt=False):
        if not decrypt:
            raise ValueError("Simulated DPAPI failure")
        return protect(data, decrypt=True)

    monkeypatch.setattr(schema, "protect", unavailable)
    with pytest.raises(ValueError, match="DPAPI"):
        clients.revise(key, token, case.correct(weight_kg=89))
    with pytest.raises(ValueError, match="DPAPI"):
        clients.save(case)
    assert clients.entries() == [(migrated, token, case)]
    assert migration.verify(paths[2]) == (2, 1, 1)


@pytest.mark.windows_profile
def test_cli(paths, capsys):
    clients.save(example())
    main(["migrate", *map(str, paths)])
    assert "v2 · 1 danışan" in capsys.readouterr().out
    with pytest.raises(SystemExit) as error:
        main(["restore", str(paths[1]), str(paths[0])])
    assert error.value.code == 1
