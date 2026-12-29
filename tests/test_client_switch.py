"""Only synthetic offline files inside the guarded pytest directory."""
import sqlite3

import pytest

from app.database import catalog, clients, client_migrations as migration, client_switch
from app.services import workspace
from app.services.case_view import example
from app.services.client_maintenance import main

pytestmark = pytest.mark.windows_profile


def prepared(tmp_path, monkeypatch, version=1):
    folder = tmp_path / "profile"
    monkeypatch.setattr(catalog, "ROOT", folder)
    with clients.database(create=True, writable=True):
        pass
    owner = clients.save(example())
    clients.save(example())
    active = folder / "clients.sqlite3"
    if version == 2:
        folder = tmp_path / "v2"
        folder.mkdir()
        active = migration.migrate_v1_to_v2(active, tmp_path / "v1.backup", folder / active.name)
        monkeypatch.setattr(catalog, "ROOT", folder)
        clients.revise(owner, clients.entries()[1][1], example().correct(weight_kg=81))
    candidate = tmp_path / "candidate.sqlite3"
    migration.prepare_workspace(active, tmp_path / "original.sqlite3", candidate,
                                migration.verify(active), migration.file_stamp(active))
    return active, candidate, tmp_path / "before.sqlite3"


@pytest.mark.parametrize("version", [1, 2])
def test_preview_apply_reopen_and_rollback(tmp_path, monkeypatch, capsys, version):
    active, candidate, backup = prepared(tmp_path, monkeypatch, version)
    old = migration._read(active)
    before = active.read_bytes()
    ready = candidate.read_bytes()
    args = ["activate", str(active), str(candidate), str(backup)]
    with pytest.raises(SystemExit) as error:
        main([*args, "--app"])
    assert error.value.code == 2
    main(args)
    assert "Önizleme" in capsys.readouterr().out
    assert not backup.exists() and active.read_bytes() == before
    main([*args, "--apply"])
    assert "v3 · 2 danışan" in capsys.readouterr().out
    assert clients.supports_workspace()
    assert migration._read(active) == migration._read(candidate)
    assert migration._read(backup) == old
    assert candidate.read_bytes() == ready
    full = tmp_path / "full.sqlite3"
    main(["rollback", str(active), str(backup), str(full), "--apply"])
    assert migration._read(active) == old
    assert migration._read(full) == migration._read(candidate)
    assert migration.verify(active) == (version, 2, version + 1)


def test_post_commit_check_reports_applied_change(tmp_path, monkeypatch, capsys):
    active, candidate, backup = prepared(tmp_path, monkeypatch)
    def fail(path):
        raise sqlite3.OperationalError("private path")
    monkeypatch.setattr(migration, "verify", fail)
    with pytest.raises(SystemExit) as error:
        main(["activate", str(active), str(candidate), str(backup), "--apply"])
    assert error.value.code == 1
    message = capsys.readouterr().err
    assert "Geçiş uygulandı" in message and "private path" not in message
    assert migration._read(active) == migration._read(candidate)
    assert migration._read(backup)[0] == 1


def test_newer_data_requires_explicit_archive_and_roundtrips(tmp_path, monkeypatch):
    active, candidate, backup = prepared(tmp_path, monkeypatch, 2)
    client_switch.switch(active, candidate, backup, apply=True)
    owner, token, case = clients.entries()[0]
    token = clients.revise(owner, token, case.correct(weight_kg=82))
    workspace.store_lab(owner, token, dict(test="Trial", lab="Lab", sample="Serum", unit="mg/L",
        date="2026-01-01", value="2", low="0", high="3", left="≥", right="≤", matched=True))
    full = tmp_path / "full.sqlite3"
    original = migration._read(active)
    preview = client_switch.switch(active, backup, full, rollback=True)
    assert preview.newer and preview.workspace == 1
    with pytest.raises(client_switch.SwitchError, match="archive-newer"):
        client_switch.switch(active, backup, full, rollback=True, apply=True)
    assert not full.exists() and migration._read(active) == original
    client_switch.switch(active, backup, full, rollback=True, apply=True, archive_newer=True)
    assert migration._read(full) == original
    assert migration._read(active) == migration._read(backup)
    assert migration._read(migration.restore_database(full, tmp_path / "trial.sqlite3")) == original


def test_reject_changed_source_and_unsafe_paths(tmp_path, monkeypatch):
    active, candidate, backup = prepared(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        client_switch.switch(active, active, backup, apply=True)
    with pytest.raises(FileExistsError):
        client_switch.switch(active, candidate, candidate, apply=True)
    sidecar = candidate.with_name(candidate.name + "-wal")
    sidecar.write_bytes(b"trial")
    with pytest.raises(ValueError):
        client_switch.switch(active, candidate, backup, apply=True)
    assert sidecar.read_bytes() == b"trial"
    sidecar.unlink()
    clients.save(example())
    before = active.read_bytes()
    with pytest.raises(client_switch.SwitchError):
        client_switch.switch(active, candidate, backup, apply=True)
    assert active.read_bytes() == before and not backup.exists()


def test_failure_after_schema_change_rolls_back(tmp_path, monkeypatch):
    active, candidate, backup = prepared(tmp_path, monkeypatch)
    old = migration._read(active)
    real = client_switch._transfer

    def interrupt(*args):
        real(*args)
        raise sqlite3.OperationalError("simulated interruption")

    monkeypatch.setattr(client_switch, "_transfer", interrupt)
    with pytest.raises(sqlite3.OperationalError):
        client_switch.switch(active, candidate, backup, apply=True)
    assert migration._read(active) == migration._read(backup) == old


def test_concurrent_save_after_backup_is_preserved(tmp_path, monkeypatch):
    active, candidate, backup = prepared(tmp_path, monkeypatch)
    real = migration.backup_database

    def compete(*args):
        real(*args)
        clients.save(example())

    monkeypatch.setattr(migration, "backup_database", compete)
    with pytest.raises(client_switch.SwitchError, match="yedeklemeden sonra"):
        client_switch.switch(active, candidate, backup, apply=True)
    assert migration.verify(active) == (1, 3, 3)
    assert migration.verify(backup) == (1, 2, 2)


def test_journal_requires_original_backup_and_explicit_command(tmp_path, monkeypatch):
    active, candidate, backup = prepared(tmp_path, monkeypatch)
    migration.backup_database(active, backup)
    with client_switch.connection(active, writable=True) as db:
        db.execute("PRAGMA journal_mode=PERSIST")
        db.execute("PRAGMA user_version=1")
    journal = active.with_name(active.name + "-journal")
    assert journal.exists()
    with pytest.raises(ValueError):
        migration.verify(active)
    with pytest.raises(client_switch.SwitchError, match="eşleşmiyor"):
        client_switch.recover_interrupted(active, candidate)
    assert journal.exists()
    main(["recover-journal", str(active), str(backup), "--apply"])
    assert migration.verify(active) == (1, 2, 2)
    assert migration._read(active) == migration._read(backup)
    with pytest.raises(client_switch.SwitchError):
        client_switch.recover_interrupted(active, backup)
