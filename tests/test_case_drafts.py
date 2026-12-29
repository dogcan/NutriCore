import pytest

from app.database import catalog, clients, case_drafts
from app.services.case_view import example
from app.services.desktop import respond


pytestmark = pytest.mark.windows_profile


@pytest.fixture
def owner(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    key, token = clients.save_versioned(example())
    return {"client": key, "case": token}


def save(owner, **changes):
    patient = example().patient.model_dump() | {"age": "", "weight_kg": "8."}
    fields = {"name": "Synthetic draft", "patient": patient, "id": "ignored"}
    return respond(dict(owner, action="case_draft_save", fields=fields, confirmed=True) | changes)


def test_recovery_preserves_partial_fields_and_checks_token(owner):
    read = dict(owner, action="case_draft_read")
    assert respond(read) == {"draft": None}
    assert "error" in save(owner, confirmed=False)
    assert not case_drafts.folder().exists()
    original = (catalog.ROOT / "clients.sqlite3").read_bytes()
    first = save(owner)["draft"]
    assert first["patient"]["age"] == "" and first["patient"]["weight_kg"] == "8."
    assert "id" not in first
    assert respond(read)["draft"] == first
    assert b"Synthetic draft" not in case_drafts.location(owner["client"], owner["case"]).read_bytes()
    assert respond({"action": "list", "includeStatus": True})["records"][0]["hasDraft"]
    assert "error" in save(owner)
    second = save(owner, expected=first["token"])["draft"]
    delete = dict(owner, action="case_draft_delete", confirmed=True, expected=first["token"])
    assert "error" in respond(delete)
    assert respond(read)["draft"] == second
    assert respond(dict(delete, expected=second["token"])) == {"deleted": True}
    assert respond(read) == {"draft": None}
    assert (catalog.ROOT / "clients.sqlite3").read_bytes() == original


def test_wrong_owner_and_old_revision_fail_closed(owner):
    save(owner)
    path = case_drafts.location(owner["client"], owner["case"])
    other, token = clients.save_versioned(example())
    case_drafts.location(other, token).write_bytes(path.read_bytes())
    assert "error" in respond(dict(action="case_draft_read", client=other, case=token))
    assert "error" in save(dict(owner, client=other))
    assert "error" in save(dict(owner, client="../other"))
    new = clients.revise(owner["client"], owner["case"], example())
    assert not path.exists()
    assert "error" in save(owner)
    assert respond(dict(owner, action="case_draft_read", case=new)) == {"draft": None}
    clients.remove(other, expected=token)
    assert not case_drafts.location(other, token).exists()


def test_failed_write_preserves_previous_draft(owner, monkeypatch):
    first = save(owner)["draft"]

    def fail(*args):
        raise OSError("private path")

    monkeypatch.setattr(case_drafts.os, "replace", fail)
    result = save(owner, expected=first["token"])
    assert "error" in result and "private path" not in result["error"]
    assert respond(dict(owner, action="case_draft_read"))["draft"] == first


def test_independent_draft_types_require_matching_type_and_revision(owner):
    case = save(owner)["draft"]
    visit = {"mode": "correct", "weight_kg": "88.", "device": "Trial", "waist_cm": ""}
    lab = {"test": "Trial test", "low": "0", "value": "1,", "left": "≥"}
    read = dict(owner, action="case_draft_read")
    for kind, values in (("lab", lab), ("visit", visit)):
        draft = save(owner, kind=kind, fields={"values": values})["draft"]
        assert draft["values"] == values
        assert respond(dict(read, kind=kind))["draft"] == draft
    row, = respond({"action": "list", "includeStatus": True})["records"]
    assert row["hasDraft"] and row["visitDraft"] and row["labDraft"]
    base = owner["client"], owner["case"]
    path = case_drafts.location(*base, "lab")
    assert b"Trial test" not in path.read_bytes()
    path.write_bytes(case_drafts.location(*base, "visit").read_bytes())
    assert "error" in respond(dict(read, kind="lab"))
    assert respond(read)["draft"] == case
    assert respond(dict(read, kind="visit"))["draft"]["values"] == visit
    clients.revise(*base, example())
    assert not list(case_drafts.folder().iterdir())


@pytest.mark.parametrize("kind,values", [
    ("lab", {"matched": "true"}), ("lab", {"same": "true"}), ("lab", {"prior": "old"}),
    ("visit", {"mode": "new", "bmi": "25"}), ("visit", {"mode": "other"}),
    ("visit", {"mode": "correct", "age": 45}), ("../lab", {"test": "Trial"}),
])
def test_draft_rejects_approvals_derived_values_and_invalid_types(owner, kind, values):
    assert "error" in save(owner, kind=kind, fields={"values": values})
    assert not case_drafts.folder().exists()
