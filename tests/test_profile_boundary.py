"""An unavailable Windows profile must never produce unprotected records."""
import ctypes

import pytest

from app.database import catalog, clients, protection
from app.services.case_view import example
from app.services.desktop import respond


def test_missing_profile_protection_stops_before_persistence(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    if hasattr(ctypes, "WinDLL"):
        monkeypatch.setattr(protection, "ct", object())
    with pytest.raises(ValueError, match="Windows"):
        clients.save(example())
    payload = dict(action="save", confirmed=True, form=dict(
        name="Synthetic", patient=example().patient.model_dump()))
    assert respond(payload) == {"error": "Yerel kayıtlar açılamadı."}
    assert not list(tmp_path.iterdir())
