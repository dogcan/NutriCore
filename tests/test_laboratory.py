import pytest

from app.clinical.laboratory import evaluate
from app.services.desktop import respond
from app.services.lab_view import menu

BASE = dict(test="Örnek", lab="A / Y", sample="Serum, aç", unit="mg/L", date="2026-01-10",
            value="2,05001", low="0", high="2.05001", left="≥", right="≤", matched=True)


@pytest.mark.parametrize("change,state", [
    ({}, "Referans içinde"), (dict(right="<"), "Üst sınırı"), (dict(value="0"), "Referans içinde"),
    (dict(value="0", left=">"), "Alt sınırı"), (dict(value="-1", high=""), "Alt sınırı"),
    (dict(value="2.05001001", low=""), "Üst sınırı"), (dict(low="", value="0"), "Referans içinde"),
])
def test_boundaries(change, state):
    assert evaluate(BASE | change)["state"].startswith(state)


@pytest.mark.parametrize("change", [
    dict(value="NaN"), dict(value="1e2"), dict(value="<2"), dict(value=""), dict(test="  "),
    dict(matched=1), dict(lab=""), dict(sample=None), dict(unit=""), dict(date="2026-02-29"),
    dict(left="≤"), dict(right="="), dict(low="3"), dict(low="", high=""), dict(low="2.05001"),
    dict(previous="2"), dict(prior_date="2025-01-01", same=True),
    dict(previous="2", prior_date="2026-01-10", same=True),
    dict(previous="2", prior_date="2026-01-09", same=False)
])
def test_invalid(change):
    assert "error" in respond({"action": "laboratory", "scenario": BASE | change})


def test_change():
    row = respond({"action": "laboratory", "scenario":
                   dict(BASE, previous="0", prior_date="2025-01-01", same=True)})
    assert row["change"] == "+2,05001 (2025-01-01 • 0)"
    assert row["reference"] == "≥ 0 ve ≤ 2,05001"
    assert "medlineplus.gov" in row["source"]


def test_console(capsys):
    inputs = iter(["Örnek", "mg/L", "Lab", "Serum", "2026-10-12", "1,1", "", "2", "<=", "e", "h"])
    menu(lambda *_: next(inputs))
    assert "1,1 mg/L • ≤ 2 • Referans içinde" in capsys.readouterr().out
