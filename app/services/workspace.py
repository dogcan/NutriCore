"""Shared read, write and conflict rules for both interfaces."""
from contextlib import contextmanager

from app.clinical.laboratory import evaluate
from app.database import clients
from app.database.client_schema import history, validate_id
from app.database.workspace import insert, read_all
from app.models.workspace import Measurement, Plan, Record


@contextmanager
def _access(owner, case_id, write=False):
    if not owner or not case_id:
        raise ValueError("Önce kayıtlı bir v3 danışanı aç.")
    validate_id(owner)
    validate_id(case_id)
    with clients.database(writable=write) as db:
        if db.execute("PRAGMA user_version").fetchone() != (3,):
            raise ValueError("Çalışma kayıtları için danışan şeması v3 gerekli.")
        if history(db, owner)[-1][0] != case_id:
            raise clients.RevisionConflict("Vaka sürümü değişti. Taslağı koru ve kaydı yeniden aç.")
        yield db, read_all(db, owner)


def records(owner, case_id):
    with _access(owner, case_id) as (_, rows):
        return rows


def find(rows, key, kinds=("plan", "meal", "draft")):
    for row in rows:
        if row.id == key and row.content.kind in kinds:
            return row
    raise ValueError("Bu danışanda uygun kayıt bulunamadı.")


def latest(rows, record):
    return next(row for row in reversed(rows) if row.series == record.series)


def store_plan(owner, case_id, plan: Plan, *, base=None, clear_draft=None):
    """No base means a new plan. An explicit base must still be the head."""
    with _access(owner, case_id, True) as (db, rows):
        if plan.source_id:
            find(rows, plan.source_id, ("plan", "meal"))
        if base is not None:
            previous = find(rows, base, ("plan",))
            if latest(rows, previous).id != base:
                raise clients.RevisionConflict("Plan değişti. Taslağı ayrı plan olarak kaydedebilirsin.")
            if plan.kind != "plan" or plan.day != previous.content.day:
                raise ValueError("Tarih değişti. Yeni tarih için ayrı plan kaydet.")
            record = Record(case_id=case_id, content=plan, series=previous.series,
                            revision=previous.revision + 1)
        else:
            record = Record(case_id=case_id, content=plan)
        insert(db, owner, record)
        if clear_draft:
            find(rows, clear_draft, ("draft",))
            db.execute("DELETE FROM workspace_records WHERE client_id=? AND id=?", (owner, clear_draft))
        return record


def restore(owner, case_id, source, expected):
    rows = records(owner, case_id)
    original = find(rows, source, ("plan",))
    current = find(rows, expected, ("plan",))
    if original.series != current.series or original.revision >= current.revision:
        raise ValueError("Aynı planın daha eski bir sürümünü seç.")
    plan = original.content.model_copy(update={"source_id": source,
        "note": f"Sürüm {original.revision} geri yüklendi."})
    return store_plan(owner, case_id, plan, base=expected)


def lab_result(rows, data, prior_id=None):
    """Only use a stored comparison after checking ownership and measurement context."""
    inputs = dict(data)
    if prior_id:
        prior = find(rows, prior_id, ("lab",)).content.data
        if any(str(inputs.get(k, "")).strip() != prior[k].strip()
               for k in ("test", "lab", "unit", "sample")):
            raise ValueError("Test, yöntem, birim veya örnek koşulu farklı.")
        inputs.update(previous=prior["value"], prior_date=prior["date"])
    result = evaluate(inputs)
    return inputs, result


def store_lab(owner, case_id, data, prior_id=None):
    with _access(owner, case_id, True) as (db, rows):
        inputs, result = lab_result(rows, data, prior_id)
        record = Record(case_id=case_id, content=Measurement(data=inputs, prior_id=prior_id))
        insert(db, owner, record)
        return record, result


def refresh_plan(plan):
    from dataclasses import replace
    from app.database.catalog import read_catalog
    from app.database.meal import refreshed_line

    with read_catalog() as db:
        db.execute("BEGIN")
        entries = tuple(replace(entry, lines=tuple(refreshed_line(db, line) for line in entry.lines))
                        for entry in plan.entries)
    return Plan.model_validate({**plan.model_dump(), "entries": entries})
