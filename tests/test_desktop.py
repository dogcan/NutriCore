import pytest

from app.database import catalog, clients
from app.services.case_view import example
from app.services.desktop import respond


@pytest.fixture(autouse=True)
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)


def form():
    return {"name": "Örnek", "patient": example().patient.model_dump()}


def test_list_counts_unreadable_without_disclosing_identifiers(monkeypatch, tmp_path):
    monkeypatch.setattr(clients, "entries", lambda: [
        ("hidden", "private", None), ("visible", None, example()), ("hidden2", None, None)])
    records = respond({"action": "list"})
    assert [row["id"] for row in records] == ["visible"]
    assert respond({"action": "list", "includeStatus": True}) == {"records": records, "unreadable": 2}
    assert not list(tmp_path.iterdir())


def test_active_check_does_not_create_or_select_files(tmp_path):
    request = {"action": "backup_verify_active", "source": str(tmp_path / "other.sqlite3")}
    assert "bulunamadı" in respond(request)["error"]
    assert not list(tmp_path.iterdir())
    path = tmp_path / "clients.sqlite3"
    path.write_bytes(b"synthetic invalid file")
    result = respond(request)
    assert "doğrulanamadı" in result["error"]
    assert str(tmp_path) not in str(result)
    assert path.read_bytes() == b"synthetic invalid file"


def test_summary_no_storage(tmp_path):
    data = form()
    data["patient"].update(height_cm=200, weight_kg=100)
    result = respond({"action": "summary", "form": data})
    assert float(result["bmi"]) == 25
    assert not result["within"]
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("bad", [None, {}, {"action": "save", "form": form()},
                                 {"action": "delete"}, {"action": "summary", "form": {}}])
def test_invalid_request(bad):
    assert "error" in respond(bad)
    assert not clients.records()


@pytest.mark.windows_profile
def test_copy_preserves_history():
    key = clients.save(example())
    data, = respond({"action": "list"})
    assert data["id"] == key
    data["patient"]["weight_kg"] = 80
    result = respond({"action": "save", "form": data, "confirmed": True})
    assert result["id"] != key
    (_, copy), (_, original) = clients.records()
    assert copy.nutrition == original.nutrition
    assert copy.composition is None
    assert original == example()
    assert copy.patient.weight_kg == 80
