"""Synthetic v3 round trips through console, desktop and offline copies."""
from datetime import date, timedelta
from time import perf_counter
from decimal import Decimal as D
import sqlite3

import pytest

from app.database import catalog, clients, client_migrations as migration, client_schema
from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.engine.targets import Target
from app.models.case import Session
from app.models.workspace import Plan
from app.services import workspace
from app.services.case_view import example
from app.services.desktop import respond
from app.services.workspace_view import archive_menu, autosave, lab_menu

LAB = dict(test="Ölçüm", lab="Merkez / yöntem", sample="Serum", unit="mg/L", date="2026-01-01",
           value="2,05001", low="0", high="2.05001", left="≥", right="≤", matched=True)


def ask(*values):
    answers = iter(values)
    return lambda *_: next(answers)


@pytest.fixture
def active(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    with clients.database(create=True, writable=True):
        pass
    key = clients.save(example())
    v1 = tmp_path / "clients.sqlite3"
    v2 = migration.migrate_v1_to_v2(v1, tmp_path / "backup1", tmp_path / "v2")
    folder = tmp_path / "v3"
    folder.mkdir()
    original = v2.read_bytes()
    output = migration.migrate_v2_to_v3(v2, tmp_path / "backup2", folder / "clients.sqlite3")
    assert v2.read_bytes() == original
    assert migration.verify(output) == (3, 1, 1)
    monkeypatch.setattr(catalog, "ROOT", folder)
    form, = respond({"action": "list"})
    assert form["workspace"] and form["id"] == key
    return key, form["revision"]


@pytest.mark.windows_profile
def test_active_check_includes_workspace_history(active):
    workspace.store_lab(*active, LAB)
    path = catalog.ROOT / "clients.sqlite3"
    before = path.read_bytes()
    request = {"action": "backup_verify_active"}
    assert respond(request) == {"schema": 3, "clients": 1, "revisions": 1}
    assert path.read_bytes() == before
    with clients.database(writable=True) as db:
        db.execute("UPDATE workspace_records SET payload=?", (b"invalid",))
    damaged = path.read_bytes()
    result = respond(request)
    assert "doğrulanamadı" in result["error"]
    assert active[0] not in str(result)
    assert path.read_bytes() == damaged


@pytest.mark.windows_profile
def test_first_desktop_record_reopens_with_plan_and_measurement(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    form = {"name": "Kurgusal", "patient": example().patient.model_dump()}
    saved = respond({"action": "save", "form": form, "confirmed": True})
    assert saved["workspace"] and saved["revision"]
    opened, = respond({"action": "list"})
    owner = opened["id"], opened["revision"]
    assert owner == (saved["id"], saved["revision"])
    first = workspace.store_plan(*owner, plan())
    lab, _ = workspace.store_lab(*owner, LAB)
    assert workspace.records(*owner) == [first, lab]
    assert migration.verify(tmp_path / "clients.sqlite3") == (3, 1, 1)


def session(active):
    key, token = active
    s = Session()
    s.add(example(), key)
    s.workspace.revision_id = token
    return s


def plan(**changes):
    nutrients = (
        Nutrient("energy", "Enerji", "kcal", total([D("50.000000001")])),
        Nutrient("protein", "Protein", "g", total([D(2), None])),
        Nutrient("na", "Na", "mg", total([D(0)])),
        Nutrient("fiber", "Lif", "g", total([None])))
    item = Item("Özel tarif", D("178.25"), nutrients, 3, source="Kart 1", recipe_id=1,
                recipe_revision=2, ingredients=(("123", "Kaynak", D("99.31")),))
    entry = Entry("Kahvaltı", "09:45", (Line(item, D("0.7"), "porsiyon"),))
    return Plan(**(dict(entries=(entry,), day=date(2026, 12, 1), title="Gün A",
                       targets=(Target("energy", "kcal", D(50), D(55)),)) | changes))


def call(active, action, **data):
    return respond(dict(client=active[0], case=active[1], action=action, **data))


@pytest.mark.windows_profile
def test_console_to_desktop_frozen_values_and_copy(active):
    s = session(active)
    s.workspace.daily_plan[:] = plan().entries
    archive_menu(ask("1", "2026-12-01", "Gün A", "", "e"), s)
    first, = call(active, "plan_list")
    opened = call(active, "plan_open", id=first["id"])
    meals = opened["meals"]
    values = call(active, "plan", meals=meals)["nutrients"]
    assert D(values[0]["value"]) == D("50.000000001") * D("0.7") / 3
    assert values[1]["gaps"] == (1,)
    assert D(values[2]["value"]) == 0 and values[3]["value"] is None
    assert not (catalog.ROOT / "foods.sqlite3").exists()
    payload = dict(date="2026-12-02", title="Gün B", meals=meals, source=first["id"])
    assert "error" in call(active, "plan_save", **payload)
    copy = call(active, "plan_save", **payload, confirmed=True)
    assert copy["series"] != first["series"]
    copied = workspace.find(workspace.records(*active), copy["id"])
    assert copied.content.entries == plan().entries
    assert "error" in call(active, "plan_save", **payload, base=first["id"], confirmed=True)
    meals[0]["lines"][0].update(grams="100", nutrients=[], energy="0")
    changed = call(active, "plan", meals=meals)
    assert D(changed["nutrients"][0]["value"]) == D("50.000000001") * 100 / D("178.25")
    assert "error" in call(clients.save_versioned(example()), "plan", meals=meals)


@pytest.mark.windows_profile
def test_revision_conflict_restore_and_dates(active):
    first = workspace.store_plan(*active, plan())
    alternative = workspace.store_plan(*active, plan(title="Alternatif"))
    assert alternative.series != first.series
    second = workspace.store_plan(*active, plan(title="Yeni"), base=first.id)
    with pytest.raises(clients.RevisionConflict):
        workspace.store_plan(*active, plan(), base=first.id)
    with pytest.raises(ValueError):
        workspace.restore(*active, alternative.id, second.id)
    restored = workspace.restore(*active, first.id, second.id)
    assert restored.revision == 3 and restored.content.entries == first.content.entries
    assert restored.content.targets == first.content.targets
    assert workspace.records(*active) == [first, alternative, second, restored]
    other = clients.save_versioned(example())
    assert not workspace.records(*other)
    with pytest.raises(ValueError):
        workspace.store_plan(*other, plan(), base=restored.id)
    clients.revise(*active, example().correct(weight_kg=80))
    with pytest.raises(clients.RevisionConflict):
        workspace.store_plan(*active, plan())


def test_empty_slots_only_belong_to_valid_drafts():
    slot = dict(position=0, name="Ara", at="10:30")
    assert "empty_meals" not in plan().model_dump()
    for values in ([slot, slot], [dict(slot, position=1)], [dict(slot, position=-1)],
                   [dict(slot, name=" ")], [dict(slot, at="27:90")], []):
        with pytest.raises(ValueError):
            plan(kind="draft", entries=(), targets=(), empty_meals=values)
    for kind in ("meal", "plan"):
        with pytest.raises(ValueError):
            plan(kind=kind, empty_meals=[slot])


@pytest.mark.windows_profile
def test_empty_draft_roundtrip_and_console_isolation(active, capsys):
    original = workspace.store_plan(*active, plan())
    slots = [dict(name="Ara", at="10:00", lines=[]), dict(name="Ara", at="", lines=[])]
    data = dict(title="Yarın", date="2026-12-02", meals=slots, source=original.id, confirmed=True)
    assert "error" in call(active, "plan_save", **data)
    draft = call(active, "plan_save", **data, kind="draft")
    assert call(active, "plan_open", id=draft["id"])["meals"] == slots
    assert "error" in call(active, "plan", meals=slots)
    assert migration.verify(catalog.ROOT / "clients.sqlite3") == (3, 1, 1)
    current = session(active)
    current.workspace.daily_plan[:] = plan().entries
    archive_menu(ask("2", "1"), current)
    assert "yalnız boş öğünlerden" in capsys.readouterr().out
    assert tuple(current.workspace.daily_plan) == plan().entries
    meal, = call(active, "plan_open", id=original.id)["meals"]
    assert call(active, "plan", meals=[meal], targetSource=draft["id"])["targets"]
    bad = dict(data, meals=[dict(slots[0], at="25:40")])
    assert "error" in call(active, "plan_save", **bad, kind="draft", clearDraft=draft["id"])
    assert call(active, "plan_open", id=draft["id"])["meals"] == slots


@pytest.mark.windows_profile
def test_template_copy_keeps_snapshot_without_inheriting_targets(active):
    original = workspace.store_plan(*active, plan())
    opened = call(active, "plan_open", id=original.id)
    copied = call(active, "plan_save", meals=opened["meals"], date="2026-12-29",
                  title="Yeni plan", kind="plan", confirmed=True)
    assert copied["series"] != opened["series"] and copied["version"] == 1
    assert copied["source"] is None and copied["note"] == ""
    source = call(active, "plan", meals=opened["meals"], targetSource=original.id)
    result = call(active, "plan", meals=copied["meals"], targetSource=copied["id"])
    assert source["targets"] and "targets" not in result
    assert result["nutrients"] == source["nutrients"]
    assert call(active, "plan_open", id=original.id) == opened


@pytest.mark.windows_profile
def test_mixed_draft_keeps_order_snapshot_indices_and_nutrients(active):
    original = workspace.store_plan(*active, plan())
    meal, = call(active, "plan_open", id=original.id)["meals"]
    second = dict(meal, name="Akşam", at="19:00")
    empty = dict(name="Ara", at="11:30", lines=[])
    meals = [empty, meal, empty, second, dict(empty, at="")]
    data = dict(title="Karışık", date="2026-12-02", confirmed=True, source=original.id)
    draft = call(active, "plan_save", **data, meals=meals, kind="draft")
    result = call(active, "plan_open", id=draft["id"])["meals"]
    assert [(m["name"], m["at"]) for m in result] == [(m["name"], m["at"]) for m in meals]
    filled = [m for m in result if m["lines"]]
    assert [m["lines"][0]["snapshot"]["meal"] for m in filled] == [0, 1]
    assert call(active, "plan", meals=filled) == call(active, "plan", meals=[meal, second])
    restored = clients.restore_history(clients.backup(active[0]))
    cloned = workspace.records(restored, clients.entries()[0][1])[-1]
    assert call((restored, cloned.case_id), "plan_open", id=cloned.id)["meals"][2] == empty
    final = call(active, "plan_save", **data, meals=filled, clearDraft=draft["id"])
    assert len(final["meals"]) == 2
    assert "error" in call(active, "plan_open", id=draft["id"])


@pytest.mark.windows_profile
def test_meal_and_draft_recovery(active):
    s = session(active)
    s.workspace.meal_lines[:] = plan().entries[0].lines
    archive_menu(ask("5", "2026-12-01", "Sabah", "", "e"), s)
    reopened = session(active)
    archive_menu(ask("2", "1", "e"), reopened)
    assert reopened.workspace.meal_lines == s.workspace.meal_lines
    s.workspace.daily_plan[:] = plan().entries
    autosave(s)
    old = s.workspace.draft_id
    autosave(s)
    assert old != s.workspace.draft_id
    assert len(workspace.records(*active)) == 2
    archive_menu(ask("2", "1", "e"), reopened)
    assert reopened.workspace.daily_plan == s.workspace.daily_plan
    archive_menu(ask("1", "2026-01-01", "Kurtarılan", "", "e"), reopened)
    assert [r.content.kind for r in workspace.records(*active)] == ["meal", "plan"]


@pytest.mark.windows_profile
def test_lab_history_checks(active, capsys):
    prior, _ = workspace.store_lab(*active, LAB)
    data = dict(LAB, date="2026-01-02", value="3", same=True)
    for change in (dict(same=False), dict(date=LAB["date"]), dict(lab="B"),
                   dict(test="X"), dict(sample="Y"), dict(unit="g")):
        with pytest.raises(ValueError):
            workspace.store_lab(*active, data | change, prior.id)
    assert "error" in call(clients.save_versioned(example()), "lab_save", scenario=data,
                           prior=prior.id, confirmed=True)
    result = call(active, "lab_save", scenario=data, prior=prior.id, confirmed=True)
    assert result["change"].startswith("+0,94999")
    assert len(call(active, "lab_list")) == 2
    lab_menu(ask("0"), session(active))
    assert "+0,94999" in capsys.readouterr().out


@pytest.mark.windows_profile
def test_backups_and_deletion(active, tmp_path):
    first = workspace.store_plan(*active, plan())
    workspace.store_plan(*active, plan(source_id=first.id), base=first.id)
    prior, _ = workspace.store_lab(*active, LAB)
    workspace.store_lab(*active, dict(LAB, date="2026-02-01", same=True), prior.id)
    archive = clients.backup(active[0])
    source = catalog.ROOT / "clients.sqlite3"
    for path in (source, archive):
        assert b"2,05001" not in path.read_bytes()
        assert "Özel tarif".encode() not in path.read_bytes()
    saved = migration.backup_database(source, tmp_path / "full")
    restored = migration.restore_database(saved, tmp_path / "restored")
    assert migration.verify(restored) == (3, 1, 1)
    with client_schema.connection(restored) as db:
        assert client_schema.verify_contents(db, 3)[1][active[0]] == workspace.records(*active)
    new = clients.restore_history(archive)
    key, token, _ = clients.entries()[0]
    assert new == key != active[0]
    rows = workspace.records(key, token)
    assert rows[1].content.source_id == rows[0].id != first.id
    assert rows[3].content.prior_id == rows[2].id != prior.id
    clients.remove(key, expected=token)
    assert len(workspace.records(*active)) == 4


@pytest.mark.windows_profile
def test_wrong_owner_and_tampering(active, tmp_path):
    other = clients.save_versioned(example())
    workspace.store_plan(*active, plan())
    with pytest.raises(sqlite3.IntegrityError), clients.database(writable=True) as db:
        db.execute("UPDATE workspace_records SET case_id=?", (other[1],))
    with clients.database(writable=True) as db:
        db.execute("UPDATE workspace_records SET client_id=?, case_id=?", other)
    with pytest.raises(ValueError):
        migration.backup_database(catalog.ROOT / "clients.sqlite3", tmp_path / "bad")
    with pytest.raises(ValueError):
        workspace.records(*other)



@pytest.mark.windows_profile
def test_live_frozen_and_refreshed_catalog(active):
    from app.database.usda import SOURCE
    with catalog.catalog() as db:
        db.execute("INSERT INTO sources VALUES(1,?,?, 'test', NULL)", SOURCE)
        db.execute("INSERT INTO foods VALUES(1,1,'123','Test','raw')")
        db.execute("INSERT INTO food_nutrients VALUES(1,'energy',25,'reported',1,'synthetic')")
    meals = [{"name": "Öğle", "at": "12:00", "lines": [{"fdc": "123", "grams": "100"}]}]
    payload = dict(title="Test", date="2026-12-01", confirmed=True)
    saved = call(active, "plan_save", meals=meals, **payload)
    with catalog.catalog() as db:
        db.execute("UPDATE food_nutrients SET amount=90")
    frozen = call(active, "plan_open", id=saved["id"])
    refreshed = call(active, "plan_open", id=saved["id"], refresh=True)
    for result, value in ((frozen, 25), (refreshed, 90)):
        report = call(active, "plan", meals=result["meals"])
        assert D(next(n["value"] for n in report["nutrients"] if n["code"] == "energy")) == value
    revision = call(active, "plan_save", meals=refreshed["meals"], base=saved["id"], **payload)
    assert revision["version"] == 2
    assert workspace.records(*active)[0].content.entries[0].lines[0].item.source.endswith("raw")
    assert len(workspace.records(*active)) == 2


@pytest.mark.windows_profile
def test_draft_cleanup_is_atomic(active):
    draft = workspace.store_plan(*active, plan(kind="draft"))
    saved = workspace.store_plan(*active, plan())
    with pytest.raises(ValueError):
        workspace.store_plan(*active, plan(), clear_draft=saved.id)
    assert workspace.records(*active) == [draft, saved]
    with pytest.raises(ValueError):
        workspace.store_plan(*active, plan(), clear_draft="missing")
    assert workspace.records(*active) == [draft, saved]


@pytest.mark.windows_profile
def test_workspace_migration_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    with clients.database(create=True, writable=True):
        pass
    clients.save(example())
    v2 = migration.migrate_v1_to_v2(tmp_path / "clients.sqlite3", tmp_path / "old", tmp_path / "v2")
    before = v2.read_bytes()
    real = migration.verify_contents

    def fail(db, version):
        if version == 3:
            raise ValueError("simulated")
        return real(db, version)

    monkeypatch.setattr(migration, "verify_contents", fail)
    with pytest.raises(ValueError, match="simulated"):
        migration.migrate_v2_to_v3(v2, tmp_path / "saved", tmp_path / "v3")
    assert v2.read_bytes() == before
    assert migration.verify(tmp_path / "saved") == migration.verify(tmp_path / "v3") == (2, 1, 1)


@pytest.mark.windows_profile
def test_long_history_round_trip(active, tmp_path, monkeypatch):
    """Measure full reads independently of synthetic fixture construction."""
    from app.database.workspace import insert
    from app.models.workspace import Measurement, Record, identifier
    from app.services.followup import Visit, prepare
    from app.services.progress_report import build

    start = date(2025, 1, 1)
    case = example().revise(day=start)
    owner, token = clients.save_versioned(case)
    expected, cases = [], []
    with clients.database(writable=True) as db:
        for i in range(100):
            day = start + timedelta(days=i)
            if i:
                case = prepare(case, Visit(mode="new", day=day, age=45, height_cm=175,
                                           weight_kg=95 - i / 10, fluid="clear"))
                token = client_schema.append_revision(db, owner, i + 1, case)
            cases.append((token, case))
            series = identifier()
            for version in range(1, 10):
                content = plan(day=day, title=f"Plan {i}", note=f"Sürüm {version}")
                row = Record(case_id=token, series=series, revision=version, content=content)
                insert(db, owner, row)
                expected.append(row)
            lab = Measurement(data={**LAB, "date": day.isoformat(), "test": f"Test {i}"})
            row = Record(case_id=token, content=lab)
            insert(db, owner, row)
            expected.append(row)

    def timed(label, function, *args):
        begin = perf_counter()
        result = function(*args)
        print(f"{label}: {perf_counter() - begin:.3f} s")
        return result

    source = catalog.ROOT / "clients.sqlite3"
    print(f"SQLite: {source.stat().st_size} bytes")
    report = timed("report", build, owner, token)
    dates = [c.day.isoformat() for _, c in cases]
    for key in ("rows", "plans", "labs"):
        assert [r["revision"] for r in report[key]] == list(range(1, 101))
    assert [r["day"] for r in report["rows"]] == dates
    assert [(r["visit"], r["date"], r["version"], r["title"]) for r in report["plans"]] == [
        (day, day, 9, f"Plan {i}") for i, day in enumerate(dates)]
    assert [(r["visit"], r["date"], r["test"]) for r in report["labs"]] == [
        (day, day, f"Test {i}") for i, day in enumerate(dates)]
    other = build(*active)
    assert other["plans"] == other["labs"] == []
    saved = timed("backup", migration.backup_database, source, tmp_path / "history.backup")
    destination = tmp_path / "restored"
    destination.mkdir()
    timed("restore", migration.restore_database, saved, destination / "clients.sqlite3")
    monkeypatch.setattr(catalog, "ROOT", destination)
    with clients.database() as db:
        assert client_schema.history(db, owner) == cases
    assert timed("archive", workspace.records, owner, token) == expected
    assert timed("restored report", build, owner, token) == report
    assert not (destination / "foods.sqlite3").exists()


@pytest.mark.parametrize("blocked", ["case", "plan"])
@pytest.mark.windows_profile
def test_unreadable_backup_stops_before_restore(active, tmp_path, monkeypatch, blocked):
    from app.database import workspace as archive

    record = workspace.store_plan(*active, plan())
    source = catalog.ROOT / "clients.sqlite3"
    backup = migration.backup_database(source, tmp_path / "protected.backup")
    destination = tmp_path / "recovered.sqlite3"
    original = source.read_bytes(), backup.read_bytes()

    def unavailable(data, *, decrypt=False):
        assert decrypt
        raise ValueError("Simulated DPAPI read failure")

    with monkeypatch.context() as patch:
        patch.setattr(client_schema if blocked == "case" else archive, "protect", unavailable)
        with pytest.raises(ValueError, match="DPAPI read"):
            migration.verify(backup)
        with pytest.raises(ValueError, match="DPAPI read"):
            migration.restore_database(backup, destination)
        assert not destination.exists()
        assert (source.read_bytes(), backup.read_bytes()) == original

    migration.restore_database(backup, destination)
    with client_schema.connection(destination) as db:
        assert archive.read_all(db, active[0]) == [record]


@pytest.mark.windows_profile
def test_single_client_backup_unavailable_then_readable(active, monkeypatch):
    plan_row = workspace.store_plan(*active, plan())
    lab_row, _ = workspace.store_lab(*active, LAB)
    backup = clients.backup(active[0])
    source = catalog.ROOT / "clients.sqlite3"
    original = source.read_bytes(), backup.read_bytes()

    def unavailable(data, *, decrypt=False):
        assert decrypt
        raise ValueError("Simulated DPAPI read failure")

    with monkeypatch.context() as patch:
        patch.setattr(clients, "protect", unavailable)
        assert clients.backups() == [(backup, None)]
        with pytest.raises(ValueError, match="DPAPI read"):
            clients.restore_history(backup)
        assert (source.read_bytes(), backup.read_bytes()) == original

    assert migration.verify(source) == (3, 1, 1)
    restored = clients.restore_history(backup)
    assert restored != active[0]
    token, = [t for key, t, _ in clients.entries() if key == restored]
    rows = workspace.records(restored, token)
    assert [r.content for r in rows] == [plan_row.content, lab_row.content]
    assert all(r.case_id == token for r in rows)
    assert workspace.records(*active) == [plan_row, lab_row]
    assert backup.read_bytes() == original[1]
