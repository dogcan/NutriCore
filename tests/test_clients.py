import sqlite3
from uuid import uuid4

import pytest

from app.database import catalog, clients, client_schema
from app.models.case import Session
from app.services.case_view import example
from app.services.client_view import client_menu


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)


def menu(session, *args):
    stream = iter(args)
    client_menu(lambda *_: next(stream), session)


@pytest.mark.windows_profile
def test_listing_validates_full_histories_in_one_query_across_batches():
    oldest, token = clients.save_versioned(example())
    long, gap, corrupt, missing, newest = [uuid4().hex for _ in range(5)]
    with clients.database(writable=True) as db:
        for key in (long, gap, corrupt, missing, newest):
            db.execute("INSERT INTO clients(id) VALUES(?)", (key,))
        for n in range(1, 141):
            last = example().revise(name=f"Trial {n}")
            latest = client_schema.append_revision(db, long, n, last)
        for n in (1, 3):
            client_schema.append_revision(db, gap, n, example())
        for n in (1, 2):
            client_schema.append_revision(db, corrupt, n, example())
        db.execute("UPDATE case_revisions SET payload=? WHERE client_id=? AND revision=1",
                   (b"invalid", corrupt))
        first = client_schema.append_revision(db, newest, 1, example())
    expected = [(newest, first, example()), (missing, None, None), (corrupt, None, None),
                (gap, None, None), (long, latest, last), (oldest, token, example())]
    with clients.database() as db:
        queries = []
        db.set_trace_callback(queries.append)
        assert list(clients._latest_entries(db)) == expected
        assert len(queries) == 1
    assert clients.entries() == expected
    with clients.database(writable=True) as db:
        db.execute("UPDATE case_revisions SET payload=? WHERE client_id=? AND revision=2",
                   (b"invalid", long))
    expected[-2] = (long, None, None)
    assert clients.entries() == expected


@pytest.mark.windows_profile
def test_large_listing_preserves_order_and_never_reuses_decrypted_cases(monkeypatch):
    keys = [clients.save(example().revise(name=f"Trial {i}")) for i in range(40)]
    rows = clients.entries()
    assert [key for key, _, _ in rows] == keys[::-1]
    assert [case.name for _, _, case in rows] == [f"Trial {i}" for i in reversed(range(40))]

    def unavailable(data, *, decrypt=False):
        assert decrypt
        raise ValueError("Simulated profile failure")

    with monkeypatch.context() as patch:
        patch.setattr(client_schema, "protect", unavailable)
        assert clients.entries() == [(key, None, None) for key in reversed(keys)]
    assert clients.entries() == rows


@pytest.mark.windows_profile
def test_workspace_identity_and_isolation():
    session = Session()
    session.workspace.meal_lines.append("independent")
    session.add(example())
    key = session.active
    session.workspace.daily_plan.append("A")
    session.workspace.meal_lines.append("B")
    menu(session, "7", "e")
    assert clients.supports_workspace()
    assert session.workspace.revision_id == clients.entries()[0][1]
    assert clients.records() == [(key, example())]
    session.save(example().correct(weight_kg=80))
    with pytest.raises(ValueError, match="zaten"):
        menu(session, "7", "e")
    session.add(example().revise(name="other"))
    assert not session.workspace.daily_plan and not session.workspace.meal_lines
    menu(session, "2", "1")
    assert session.active == key and session.current.patient.weight_kg == 80
    assert session.workspace.daily_plan == ["A"]
    assert session.workspace.meal_lines == ["B"]
    reopened = Session()
    menu(reopened, "2", "1")
    assert reopened.active == key and reopened.current == example()
    assert not reopened.workspace.daily_plan


@pytest.mark.windows_profile
def test_same_label_records_keep_independent_plans():
    first = clients.save(example())
    second = clients.save(example())
    session = Session()
    menu(session, "2", "1")
    assert session.active == second
    session.workspace.daily_plan.append("second")
    menu(session, "2", "2", "other")
    assert session.active == first
    assert not session.workspace.daily_plan
    menu(session, "2", "1")
    assert session.workspace.daily_plan == ["second"]


@pytest.mark.parametrize("suffix", ["-journal", "-shm", "-wal", ""])
def test_first_save_preserves_existing_files(tmp_path, suffix):
    path = tmp_path / ("clients.sqlite3" + suffix)
    content = b"existing" if suffix else b""
    path.write_bytes(content)
    with pytest.raises(ValueError):
        clients.save(example())
    assert list(tmp_path.iterdir()) == [path]
    assert path.read_bytes() == content


@pytest.mark.windows_profile
@pytest.mark.parametrize("failure", ["race", "permission", "interrupted"])
def test_first_save_never_publishes_partial_data(tmp_path, monkeypatch, failure):
    path = tmp_path / "clients.sqlite3"
    publish = clients._publish_new
    verify = clients.verify_contents

    def compete(staged, target):
        if failure == "permission":
            raise PermissionError("synthetic")
        target.write_bytes(b"other writer")
        publish(staged, target)

    def interrupt(db, version):
        verify(db, version)
        raise RuntimeError("interrupted")

    if failure == "interrupted":
        monkeypatch.setattr(clients, "verify_contents", interrupt)
    else:
        monkeypatch.setattr(clients, "_publish_new", compete)
    errors = {"race": clients.RevisionConflict, "permission": PermissionError, "interrupted": RuntimeError}
    with pytest.raises(errors[failure]):
        clients.save(example())
    if failure == "race":
        assert path.read_bytes() == b"other writer"
        assert list(tmp_path.iterdir()) == [path]
    else:
        assert not list(tmp_path.iterdir())


def test_non_uuid_cannot_be_used_as_public_key(tmp_path):
    with pytest.raises(ValueError):
        clients.save(example(), client_id="label")
    assert not list(tmp_path.iterdir())


@pytest.mark.windows_profile
def test_persistent_snapshot(tmp_path):
    with clients.database(create=True, writable=True):
        pass
    case = example().revise(name="Kurgusal Örnek")
    key = clients.save(case)
    assert clients.records() == [(key, case)]
    assert case.name.encode() not in (tmp_path / "clients.sqlite3").read_bytes()
    assert not (tmp_path / "foods.sqlite3").exists()
    with clients.database() as db, pytest.raises(sqlite3.OperationalError):
        db.execute("DELETE FROM records")


@pytest.mark.windows_profile
def test_backup_recovery():
    case = example()
    key = clients.save(case)
    session = Session()
    menu(session, "3", "1")
    menu(session, "5", "1", "h")
    assert clients.records() == [(key, case)]
    menu(session, "5", "1", "e")
    assert clients.records() == []
    menu(session, "4", "1")
    assert session.current == case
    menu(session, "1", "e")
    menu(session, "6", "1", "e")
    assert not clients.backups()
    assert clients.records()[0][1] == case


@pytest.mark.windows_profile
def test_duplicate_and_cancel(tmp_path):
    session = Session()
    session.add(example())
    menu(session, "1", "h")
    assert not list(tmp_path.iterdir())
    menu(session, "1", "e")
    menu(session, "2", "1", "Kopya")
    assert session.current.name == "Kopya"
    assert len(session.cases) == 2
    assert len(clients.records()) == 1


@pytest.mark.parametrize("sql", ["PRAGMA user_version=2", "PRAGMA application_id=0",
                                 "CREATE TABLE other(value)"])
@pytest.mark.windows_profile
def test_refuse_incompatible_database(sql):
    clients.save(example())
    with clients.database(writable=True) as db:
        db.execute(sql)
    with pytest.raises(ValueError, match="uyumsuz"):
        clients.save(example())


@pytest.mark.windows_profile
def test_corrupt_copy_isolated():
    with clients.database(create=True, writable=True):
        pass
    case = example()
    key = clients.save(case)
    path = clients.backup(key)
    path.write_bytes(b"invalid")
    clients.backup(key)
    assert [c for _, c in clients.backups() if c] == [case]
    with clients.database(writable=True) as db:
        db.execute("UPDATE records SET payload=?", (b"invalid",))
    with pytest.raises(ValueError):
        menu(Session(), "2", "1")
    clients.save(case)
    assert clients.records()[0][1] == case
    assert clients.records()[1][1] is None
