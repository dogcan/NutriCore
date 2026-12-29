"""Cross-process rehearsal with a synthetic catalog and a private Windows profile root."""
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from app.database import catalog, client_migrations, clients
from app.database.usda import SOURCE
from app.services import workspace


# -I deliberately bypasses site customizations. Install the audit guard in every
# child before importing NutriCore, including the desktop's one-shot JSON worker.
CHILD = """
import os, pathlib, sys
root = pathlib.Path(sys.argv[1]).resolve(strict=True)
assert pathlib.Path(os.environ["LOCALAPPDATA"]).resolve() == root
def guard(event, args):
    if event == "sqlite3.connect" and str(args[0]) != ":memory:":
        raw = str(args[0])
        path = (pathlib.Path.from_uri(raw.split("?", 1)[0])
                if raw.startswith("file:") else pathlib.Path(raw))
        if not path.resolve().is_relative_to(root):
            raise RuntimeError("SQLite outside test directory")
sys.addaudithook(guard)
sys.path.insert(0, ".")
if sys.argv[2] == "desktop":
    from app.services.desktop import main
else:
    from main import main
main()
"""


def run_child(root, mode, text):
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", "-c", CHILD, str(root), mode],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "LOCALAPPDATA": str(root)},
        input=text, capture_output=True, encoding="utf-8", timeout=45,
    )
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr
    return result.stdout


def console(root, commands):
    output = run_child(root, "console", "\n".join([*commands, "0", "e", ""]))
    for error in ("Değişiklik uygulanmadı", "Plan değiştirilmedi", "Öğün değiştirilmedi",
                  "Girdi hatası", "Dosya işlemi başarısız"):
        assert error not in output, output[output.index(error):][:300] if error in output else ""
    return output


def desktop(root, action, **fields):
    return json.loads(run_child(root, "desktop", json.dumps(dict(action=action, **fields))))


@pytest.fixture
def profile(tmp_path, monkeypatch):
    source = tmp_path / "source"
    monkeypatch.setattr(catalog, "ROOT", source)
    with clients.database(create=True, writable=True):
        pass
    root = tmp_path / "profile"
    folder = root / "NutriCore"
    folder.mkdir(parents=True)
    v2 = client_migrations.migrate_v1_to_v2(
        source / "clients.sqlite3", tmp_path / "v1.backup", tmp_path / "v2.sqlite3")
    client_migrations.migrate_v2_to_v3(v2, tmp_path / "v2.backup", folder / "clients.sqlite3")
    monkeypatch.setattr(catalog, "ROOT", folder)
    with catalog.catalog(folder) as db:
        db.execute("INSERT INTO sources VALUES(1,?,?, 'test', NULL)", SOURCE)
        db.execute("INSERT INTO foods VALUES(1,1,'123','Kurgusal besin','raw')")
        for code, value in (("energy", 160), ("protein", 10), ("carb_total", 12), ("fat", 8)):
            db.execute("INSERT INTO food_nutrients VALUES(1,?,?,'reported',1,'synthetic')",
                       (code, value))
    return root


def create_cases(root):
    output = console(root, [
        "1", "Deneme A", "", "45", "male", "175", "95",
        "8", *([""] * 9), "clear",
        "4", "e", "103", "107", "", "", "", "e",
        "37", "7", "e",
        "21", "2", "e", "e", "1", "1", "2", "1", "55 17 28", "", "",
        "34", "1", "Sabah", "08:00", "1", "123", "0", "125", "0", "0",
        "44", "1", "2026-12-28", "Plan A", "İlk kayıt", "e", "e",
        "45", "1", "Ölçüm A", "mg/L", "Yöntem X", "Serum", "2026-12-15",
        "2,05001", "0", "3", ">=", "<=", "e", "e",
        "1", "Deneme B", "", "32", "female", "160", "62",
        "37", "7", "e", "34", "0", "44", "0", "45", "0",
        "11", "Deneme A", "34", "0",
    ])
    assert "Senaryo 1969.65" in output and "Ölçüm kaydedildi." in output
    other, returned = output.split("Aktif vaka: Deneme B", 1)[1].split("Aktif vaka: Deneme A", 1)
    assert all(text not in other for text in ("Plan A", "Ölçüm A", "Kurgusal besin"))
    assert "Kurgusal besin" in returned


@pytest.mark.windows_profile
def test_console_restart_desktop_revision_and_offline_recovery(profile, tmp_path):
    create_cases(profile)
    b, a = desktop(profile, "list")
    assert (a["name"], b["name"]) == ("Deneme A", "Deneme B")
    owner = dict(client=a["id"], case=a["revision"])
    other = dict(client=b["id"], case=b["revision"])
    case = clients.load_version(a["id"], a["revision"])
    assert case.measures.waist_cm == 103 and case.measures.hip_cm == 107
    records = workspace.records(a["id"], a["revision"])
    assert [r.content.kind for r in records] == ["plan", "lab"]
    targets = {t.code: t.low for t in records[0].content.targets}
    assert targets == {"energy": Decimal("1969.65"), "carb_total": Decimal("1969.65") * 55 / 400,
                       "protein": Decimal("1969.65") * 17 / 400, "fat": Decimal("1969.65") * 28 / 900}
    assert desktop(profile, "plan_list", **other) == desktop(profile, "lab_list", **other) == []
    lab, = desktop(profile, "lab_list", **owner)
    assert lab["test"] == "Ölçüm A" and lab["value"] == "2,05001"
    first, = desktop(profile, "plan_list", **owner)
    assert "error" in desktop(profile, "plan_open", **other, id=first["id"])
    plan = desktop(profile, "plan_open", **owner, id=first["id"])
    assert plan["meals"][0]["lines"][0]["grams"] == "125"
    plan["meals"][0]["lines"][0]["grams"] = "150"
    preview = desktop(profile, "plan", **owner, meals=plan["meals"], targetSource=first["id"])
    energy = next(t for t in preview["targets"] if t["code"] == "energy")
    assert Decimal(energy["difference"]) == Decimal("-1729.65")
    assert energy["low"] == energy["high"] == "1969.65"
    assert energy["difference"] == "-1729.65"
    carb = next(t for t in preview["targets"] if t["code"] == "carb_total")
    assert carb["low"] == "270.826875"
    assert "error" in desktop(profile, "plan", **other, meals=[], targetSource=first["id"])
    assert workspace.records(a["id"], a["revision"]) == records
    update = dict(**owner, date=plan["date"], title=plan["title"], meals=plan["meals"],
                  source=plan["id"], base=plan["id"], confirmed=True)
    revised = desktop(profile, "plan_save", **update)
    assert revised["version"] == 2 and revised["series"] == first["series"]
    assert "error" in desktop(profile, "plan_save", **update)
    before = workspace.records(a["id"], a["revision"])
    assert before[:2] == records and before[2].content.targets == records[0].content.targets
    backup = client_migrations.backup_database(profile / "NutriCore" / "clients.sqlite3",
                                               tmp_path / "full.backup")
    recovered = tmp_path / "recovered"
    (recovered / "NutriCore").mkdir(parents=True)
    client_migrations.restore_database(backup, recovered / "NutriCore" / "clients.sqlite3")
    assert desktop(recovered, "list") == [b, a]
    assert desktop(recovered, "lab_list", **owner) == [lab]
    assert desktop(recovered, "plan_list", **other) == []
    change, = desktop(recovered, "plan_changes", **owner, id=revised["id"])
    assert change["meal"] == "Sabah" and change["food"] == "Kurgusal besin"
    assert (Decimal(change["before"]), Decimal(change["after"])) == (125, 150)
    assert "error" in desktop(recovered, "plan_changes", **other, id=revised["id"])
    assert "error" in desktop(recovered, "plan_changes", **owner, id=first["id"])
    for row, expected in ((first, 200), (revised, 240)):
        saved = desktop(recovered, "plan_open", **owner, id=row["id"])
        report = desktop(recovered, "plan", **owner, meals=saved["meals"])
        energy = next(n for n in report["nutrients"] if n["code"] == "energy")
        assert Decimal(energy["value"]) == expected
    report = desktop(recovered, "progress_report", **owner)
    plan, = report["plans"]
    assert plan["version"] == 2
    energy_target = next(t for t in plan["targets"] if t["code"] == "energy")
    assert energy_target["status"] == "altında"
    assert Decimal(energy_target["difference"]) == Decimal("-1729.65")
    assert Decimal(energy_target["percent"]) == Decimal(24000) / targets["energy"]
    assert Decimal(next(n["value"] for n in plan["nutrients"] if n["code"] == "energy")) == 240
    assert desktop(recovered, "progress_report", **other)["labs"] == []
    assert not (recovered / "NutriCore" / "foods.sqlite3").exists()
    output = console(recovered, ["37", "2", "2", "44", "8", "1", "45", "0"])
    assert "240.00" in output and "Ölçüm A" in output


@pytest.mark.windows_profile
def test_new_visit_keeps_plan_and_lab_bound_to_original_revision(profile):
    console(profile, [
        "1", "Takip A", "2025-01-01", "45", "male", "175", "95",
        "37", "7", "e",
        "34", "1", "Sabah", "08:00", "1", "123", "0", "125", "0", "0",
        "44", "1", "2025-01-01", "Plan A", "İlk kayıt", "e",
        "45", "1", "Ölçüm A", "mg/L", "Yöntem X", "Serum", "2025-01-01",
        "2,05001", "0", "3", ">=", "<=", "e", "e",
    ])
    first, = desktop(profile, "list")
    key, original = first["id"], first["revision"]
    before = workspace.records(key, original)
    assert [r.content.kind for r in before] == ["plan", "lab"]
    saved = desktop(profile, "followup_save", client=key, case=original, confirmed=True,
                    visit=dict(mode="new", day="2025-02-01", age=45, height_cm=175,
                               weight_kg=90, fluid="unknown", measures=dict(waist_cm="98.4")))
    assert workspace.records(key, saved["revision"]) == before
    assert all(r.case_id == original for r in before)
    output = console(profile, ["37", "2", "1", "46", ""])
    assert "2025-01-01 95.0 kg" in output and "2025-02-01 90.0 kg" in output
    assert "Bel 98.4" in output
    assert "error" in desktop(profile, "progress_report", client=key, case=original)
    token = clients.revise(key, saved["revision"], clients.versions(key, saved["revision"])[-1])
    workspace.store_plan(key, token, before[0].content)
    report = desktop(profile, "progress_report", client=key, case=token)
    assert [r["revision"] for r in report["rows"]] == [1, 3]
    assert [p["revision"] for p in report["plans"]] == [1, 3]
    assert report["labs"][0]["visit"] == "2025-01-01"
    assert report["labs"][0]["revision"] == 1
