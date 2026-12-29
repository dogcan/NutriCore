"""Local recovery of incomplete desktop fields. Never part of the case archive."""
from datetime import datetime
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from app.database import catalog
from app.database.client_schema import validate_id
from app.database.protection import protect


def folder():
    base = catalog.ROOT / "case_drafts"
    if base.is_symlink() or base.is_junction():
        raise ValueError
    return base


SUFFIX = {"case": "", "visit": "-visit", "lab": "-lab"}
ALLOWED = {
    "visit": set("mode day age height_cm weight_kg fluid method device waist_cm hip_cm neck_cm arm_cm "
                 "calf_cm fat_pct fm_kg ffm_kg smm_kg asm_kg grip_kg water_l phase_deg frequency_khz".split()),
    "lab": set("test unit lab sample date value low high left right prior_date previous".split()),
}


def location(owner, revision, kind="case"):
    validate_id(owner)
    validate_id(revision)
    return folder() / f"{owner}-{revision}{SUFFIX[kind]}.bin"


def mark_available(records):
    try:
        names = {p.name for p in folder().glob("*.bin")}
    except (OSError, ValueError):
        return
    for record in records:
        for kind, flag in (("case", "hasDraft"), ("visit", "visitDraft"), ("lab", "labDraft")):
            if f"{record['id']}-{record['revision']}{SUFFIX[kind]}.bin" in names:
                record[flag] = True


def fields(data, kind):
    # Partial numbers and empty strings are valid edits, not validated clinical values.
    if kind != "case":
        values = data["values"]
        if not isinstance(values, dict) or not values or not values.keys() <= ALLOWED[kind]:
            raise ValueError
        if any(not isinstance(value, str) or len(value) > 160 for value in values.values()):
            raise ValueError
        if kind == "visit" and values.get("mode") not in ("new", "correct"):
            raise ValueError
        return {"values": values}
    patient = data["patient"]
    values = {key: patient[key] for key in ("age", "gender", "height_cm", "weight_kg")}
    if any(type(v) not in (int, float, str) or len(str(v)) > 128 for v in values.values()):
        raise ValueError
    if not isinstance(data["name"], str) or len(data["name"]) > 60:
        raise ValueError
    return {"name": data["name"], "patient": values}


def operate(payload):
    from app.database import clients

    action = payload["action"]
    owner, revision = payload["client"], payload["case"]
    kind = payload.get("kind", "case")
    path = location(owner, revision, kind)
    prefix = f"NutriCore.{kind}-draft.v1:{owner}:{revision}:".encode()
    writing = action != "case_draft_read"
    if writing and payload.get("confirmed") is not True:
        raise ValueError
    # Serialize file changes with case updates and other desktop processes.
    with clients.database(writable=writing) as db:
        if clients._version(db) != 3 or clients.history(db, owner)[-1][0] != revision:
            raise ValueError
        current = None
        if path.is_symlink() or path.is_junction():
            raise ValueError
        if path.exists():
            if not path.is_file() or path.stat().st_size > 65536:
                raise ValueError
            raw = protect(path.read_bytes(), decrypt=True)
            if not raw.startswith(prefix):
                raise ValueError
            current = json.loads(raw[len(prefix):])
            validate_id(current["token"])
        if not writing:
            return {"draft": current}
        if payload.get("expected") != (current and current["token"]):
            raise ValueError
        if action == "case_draft_delete":
            path.unlink()
            return {"deleted": True}
        if action != "case_draft_save":
            raise ValueError
        draft = dict(fields(payload["fields"], kind), token=uuid4().hex,
                     saved=datetime.now().astimezone().isoformat(timespec="seconds"))
        encrypted = protect(prefix + json.dumps(draft, allow_nan=False).encode())
        path.parent.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=path.parent) as tmp:
            staged = Path(tmp) / "draft"
            with staged.open("xb") as stream:
                stream.write(encrypted)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(staged, path)
        return {"draft": draft}


def retire(owner, revision):
    # A committed update must never be reported as failed due to housekeeping.
    for kind in SUFFIX:
        try:
            location(owner, revision, kind).unlink(missing_ok=True)
        except (OSError, ValueError):
            pass
