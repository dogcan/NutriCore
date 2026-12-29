"""Profile-only snapshots of synthetic data in a disposable Windows directory."""
from datetime import date, timedelta
import io
import json
import sys

import pytest

from app.database import catalog, client_migrations, clients
from app.services import local_backups as daily
from app.services.desktop import respond


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path / "profile")


def save():
    return respond(dict(action="save", confirmed=True, form=dict(
        name="Synthetic", patient=dict(age=45, gender="male", height_cm=175, weight_kg=95))))


def enable(enabled=True):
    return respond(dict(action="backup_policy", enabled=enabled, confirmed=True))


@pytest.mark.windows_profile
@pytest.mark.parametrize("version", [1, 3])
def test_opt_in_and_first_daily_save(tmp_path, version):
    if version == 1:
        with clients.database(create=True, writable=True):
            pass
    assert not respond({"action": "backup_status"})["enabled"]
    assert "error" in respond({"action": "backup_policy", "enabled": True})
    assert "id" in save()
    assert not daily.folder().exists()
    assert enable()["enabled"]
    assert "error" in respond(dict(action="save", form={}))
    assert not daily.status()["copies"]
    assert "id" in save()
    copy, = daily.status()["copies"]
    assert "id" in save()
    assert daily.status()["copies"] == [copy]
    assert not enable(False)["enabled"]
    target = tmp_path / "restored.sqlite3"
    request = dict(action="backup_extract", id=copy["id"], target=str(target), confirmed=True)
    assert respond(request) == {"restored": True}
    assert client_migrations.verify(target) == (version, 2, 2)
    assert len(clients.records()) == 3
    before = target.read_bytes()
    assert "error" in respond(request)
    assert before == target.read_bytes()
    for path in (catalog.ROOT / "forbidden.sqlite3", tmp_path / "invalid.db"):
        assert "error" in respond(dict(request, target=str(path)))
        assert not path.exists()


def advance(monkeypatch, index):
    class Day(date):
        @classmethod
        def today(cls):
            return cls(2026, 1, 1) + timedelta(days=index)
    monkeypatch.setattr(daily, "date", Day)


@pytest.mark.windows_profile
def test_rotation_only_owns_indexed_files(monkeypatch):
    enable()
    other = daily.folder() / ("a" * 32 + ".sqlite3")
    other.write_bytes(b"unmanaged")
    for i in range(8):
        advance(monkeypatch, i)
        assert "backupWarning" not in save()
    copies = daily.status()["copies"]
    assert [c["day"] for c in copies] == [f"2026-01-0{i}" for i in range(8, 1, -1)]
    assert len(list(daily.folder().glob("*.sqlite3"))) == 8
    assert other.read_bytes() == b"unmanaged"
    enable(False)
    advance(monkeypatch, 9)
    save()
    assert daily.status()["copies"] == copies


@pytest.mark.windows_profile
def test_corrupt_or_changed_copy_is_preserved(tmp_path, monkeypatch):
    monkeypatch.setattr(daily, "KEEP", 1)
    enable()
    advance(monkeypatch, 0)
    save()
    item, = daily.status()["copies"]
    path = daily.folder() / item["id"]
    path.write_bytes(b"replaced")
    assert item["available"]
    assert daily.status()["copies"] == [dict(item, available=False)]
    target = tmp_path / "separate.sqlite3"
    assert "error" in respond(dict(action="backup_extract", confirmed=True, id=item["id"],
                                   target=str(target)))
    assert not target.exists()
    advance(monkeypatch, 1)
    assert "backupWarning" in save()
    assert path.read_bytes() == b"replaced"
    assert len(clients.records()) == 2


@pytest.mark.windows_profile
def test_backup_failure_does_not_repeat_or_hide_committed_write(monkeypatch):
    enable()
    def refuse(*args):
        raise PermissionError("sensitive label")
    monkeypatch.setattr(client_migrations, "backup_database", refuse)
    result = save()
    assert result["id"] == clients.records()[0][0]
    assert "error" not in result and "backupWarning" in result
    assert "sensitive" not in str(result)
    assert not daily.status()["copies"]
    assert len(clients.records()) == 1


@pytest.mark.windows_profile
def test_invalid_policy_cannot_enable_or_retire_files():
    enable()
    (daily.folder() / "policy.bin").write_bytes(b"invalid")
    assert "error" in respond({"action": "backup_status"})
    assert "backupWarning" in save()
    assert not list(daily.folder().glob("*.sqlite3"))


@pytest.mark.parametrize("failure,code", [(RuntimeError, "INTERNAL"), (MemoryError, "MEMORY")])
def test_ipc_error_redacts_request(monkeypatch, capsys, failure, code):
    from app.services import desktop

    def fail(payload):
        raise failure(payload["password"])

    monkeypatch.setattr(desktop, "respond", fail)
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"password":"private sample"}'))
    desktop.main()
    result = capsys.readouterr()
    assert json.loads(result.out)["code"] == code
    assert not result.err and "private sample" not in result.out
