"""Only synthetic data and dedicated temporary profiles."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.database import catalog, clients, client_migrations
from app.models.case import Session
from app.services import followup
from app.services.case_view import example, followup_menu
from app.services.desktop import respond


@pytest.fixture
def record(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    with clients.database(create=True, writable=True):
        pass
    old = example().revise(day=date(2025, 1, 1), previous=[
        dict(previous=dict(day=date(2024, 12, 1), kg=96), intent="planned")])
    key = clients.save(old)
    destination = tmp_path / "v2"
    destination.mkdir()
    client_migrations.migrate_v1_to_v2(tmp_path / "clients.sqlite3", tmp_path / "old.backup",
                                       destination / "clients.sqlite3")
    monkeypatch.setattr(catalog, "ROOT", destination)
    return key, clients.entries()[0][1], old


def save(key, token, **changes):
    visit = dict(mode="new", day="2025-01-15", age="46", height_cm="176",
                 weight_kg="90", fluid="unknown")
    return respond(dict(action="followup_save", client=key, case=token, confirmed=True,
                        visit={**visit, **changes}))


@pytest.mark.windows_profile
def test_measurements_and_intent_belong_to_each_visit(record):
    key, token, old = record
    result = save(key, token)
    current = clients.load_version(key, result["revision"])
    assert current.day == date(2025, 1, 15)
    assert current.name == old.name and current.nutrition == old.nutrition
    assert current.patient.gender == old.patient.gender
    assert current.patient.age == 46 and current.patient.height_cm == 176
    assert current.composition is None and not current.suitable
    assert current.clinical.fluid == "unknown" and current.measures.waist_cm is None
    assert current.previous[-1].previous == old.history().current
    assert [i.intent for i in current.previous] == ["unknown", "unknown"]
    assert clients.load_version(key, token) == old
    assert old.previous[0].intent == "planned"
    assert "BFP" not in followup.measurement_row(current)["values"]


@pytest.mark.windows_profile
def test_same_day_correction_is_one_point_and_backup_retains_revisions(record):
    key, token, old = record
    first = save(key, token, fluid="edema", composition={"method": "BIA", "fat_pct": "25"})
    second = save(key, first["revision"], mode="correct", measures={"waist_cm": "94.1"},
                  fluid="ascites", composition={"method": "DXA", "fm_kg": "18", "grip_kg": "0"})
    data = respond(dict(action="followup_list", client=key, case=second["revision"]))
    assert [r["day"] for r in data["rows"]] == ["2025-01-01", "2025-01-15"]
    last = data["rows"][1]
    assert last["method"] == "DXA" and last["source"] == "FM"
    assert Decimal(last["values"]["BFP"]) == 20 and last["values"]["Kavrama"] == "0"
    assert last["values"]["waist_cm"] == "94.1"
    assert data["composition"] == {"method": "DXA", "fm_kg": "18", "grip_kg": "0"}
    versions = clients.versions(key, second["revision"])
    assert len(versions) == 3 and versions[0] == old
    assert versions[1].composition.method == "BIA"
    assert versions[2].composition.fluid == "affected"
    assert versions[1].previous == versions[2].previous
    restored = clients.restore_history(clients.backup(key))
    assert restored != key
    assert clients.versions(restored, clients.entries()[0][1]) == versions


@pytest.mark.parametrize("bad", [
    {"day": 1737417600}, {"day": "2025-01-01"}, {"day": "2024-12-31"}, {"mode": "correct"},
    {"day": (date.today() + timedelta(days=1)).isoformat()},
    {"measures": {"waist_cm": "0"}}, {"weight_kg": None}, {"weight_kg": "nan"},
    {"composition": {"method": "BIA", "phase_deg": "5"}},
    {"composition": {"method": "DXA", "water_l": "42"}},
    {"composition": {"fat_pct": "20", "ffm_kg": "44"}},
    {"composition": {"fm_kg": "91"}}, {"composition": {"fluid": "clear", "fm_kg": "13"}},
    {"name": "Başka kişi"},
])
@pytest.mark.windows_profile
def test_invalid_visit_no_write(record, bad):
    key, token, old = record
    assert "error" in save(key, token, **bad)
    assert clients.versions(key, token) == [old]


@pytest.mark.windows_profile
def test_confirmation_owner_and_concurrent_update(record):
    key, token, old = record
    other, unrelated = clients.save_versioned(old)
    assert "error" in respond(dict(action="followup_list", client=other, case=token))
    assert "error" in save(key, unrelated)
    assert "onay" in respond(dict(action="followup_save", client=key, case=token, confirmed=1))["error"]
    new = clients.revise(key, token, old)
    assert "değişti" in save(key, token)["error"]
    assert "error" in respond(dict(action="followup_list", client=key, case=token))
    assert clients.versions(key, new) == [old, old]


@pytest.mark.windows_profile
def test_first_visit_date_and_v1_compatibility(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    with clients.database(create=True, writable=True):
        pass
    form = dict(name="Örnek", patient=example().patient.model_dump(), day="2025-01-15")
    first = respond(dict(action="save", confirmed=True, form=form))
    assert first["day"] == form["day"] and first["revision"] is None
    assert "error" in respond(dict(action="progress_report", client=first["id"], case=None))
    assert "error" in save(first["id"], None)
    assert clients.records()[0][1].day == date(2025, 1, 15)


@pytest.mark.windows_profile
def test_console_cancel_unsaved_case_and_reset_only_after_save(record, monkeypatch):
    key, token, old = record
    session = Session()
    session.add(old, key)
    session.workspace.revision_id = token
    session.workspace.meal_lines.append("A")
    session.workspace.daily_plan.append("B")
    session.save(old.correct(age=47))
    assert not followup_menu(session)
    session.save(old)
    for answer in ("h", "e"):
        commands = iter(["1", "2025-01-15", "", "", "88,5", "", "90", "", "", "", "", "h", answer])
        monkeypatch.setattr("builtins.input", lambda _: next(commands))
        assert followup_menu(session) == (answer == "e")
        if answer == "h":
            assert session.workspace.meal_lines == ["A"] and session.workspace.daily_plan == ["B"]
            assert clients.versions(key, token) == [old]
    assert session.workspace.revision_id != token
    assert not session.workspace.daily_plan and not session.workspace.meal_lines
    data = respond(dict(action="followup_list", client=key, case=session.workspace.revision_id))
    assert data["rows"][-1]["values"]["weight_kg"] == "88.5"
    assert data["rows"][-1]["values"]["waist_cm"] == "90"


@pytest.mark.windows_profile
def test_report_v1_message(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    with clients.database(create=True, writable=True):
        pass
    key = clients.save(example())
    assert respond(dict(action="progress_report", client=key, case=None)) == {
        "error": "Gelişim raporu için v2 veya v3 gerekli."}


def test_report_hides_unexpected_details(monkeypatch):
    from app.services import progress_report

    def fail(*args):
        raise ValueError("private record details")

    monkeypatch.setattr(progress_report, "build", fail)
    assert respond(dict(action="progress_report", client="example", case=None)) == {
        "error": "Yerel kayıtlar açılamadı."}


@pytest.mark.windows_profile
def test_progress_without_workspace(record):
    key, token, old = record
    result = respond(dict(action="progress_report", client=key, case=token))
    assert result["workspace"] is False
    assert result["plans"] == result["labs"] == []
    assert result["rows"] == [dict(followup.measurement_row(old), revision=1)]
