import sqlite3

import pytest

from app.database import catalog, clients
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
def test_workspace_identity_and_isolation():
    session = Session()
    session.workspace.meal_lines.append("independent")
    session.add(example())
    key = session.active
    session.workspace.daily_plan.append("A")
    session.workspace.meal_lines.append("B")
    menu(session, "7", "e")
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


def test_non_uuid_cannot_be_used_as_public_key(tmp_path):
    with pytest.raises(ValueError):
        clients.save(example(), client_id="label")
    assert not list(tmp_path.iterdir())


@pytest.mark.windows_profile
def test_persistent_snapshot(tmp_path):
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
