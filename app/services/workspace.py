"""Shared read, write and conflict rules for both interfaces."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from app.clinical.laboratory import evaluate
from app.database import clients
from app.database.client_schema import history, validate_id
from app.database.workspace import insert, read_all
from app.models.workspace import Measurement, Plan, Record
from app.services.menu_daily import UNITS


@contextmanager
def _access(owner, case_id, write=False):
    if not owner or not case_id:
        raise ValueError("Önce kayıtlı bir v3 danışanı aç.")
    validate_id(owner)
    validate_id(case_id)
    with clients.database(writable=write) as db:
        if db.execute("PRAGMA user_version").fetchone() != (3,):
            raise ValueError("Çalışma kayıtları için danışan şeması v3 gerekli.")
        latest_id, case = history(db, owner)[-1]
        if latest_id != case_id:
            raise clients.RevisionConflict("Vaka sürümü değişti. Taslağı koru ve kaydı yeniden aç.")
        yield db, read_all(db, owner), case


def records_with_age(owner, case_id):
    """Read the saved age and plan snapshots at the same verified revision."""
    with _access(owner, case_id) as (_, rows, case):
        return rows, case.patient.age


def records(owner, case_id):
    with _access(owner, case_id) as (_, rows, _):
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
    with _access(owner, case_id, True) as (db, rows, _):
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


def _week_note(position, varied):
    return f"Haftalık menü · {position}/7" + (" · Tarihe özel hedefler" if varied else "")


def weeks(rows):
    """Group only complete original batches in one owner's protected v3 archive."""
    batches = {}
    for row in rows:
        plan = row.content
        if (plan.kind == "plan" and row.revision == 1 and plan.source_id is None
                and plan.note.startswith("Haftalık menü · ")):
            batches.setdefault((row.case_id, row.created), []).append(row)
    for batch in batches.values():
        if len(batch) != 7:
            continue
        batch.sort(key=lambda r: r.content.day)
        first = batch[0].content
        varied = any(r.content.targets != first.targets for r in batch)
        if varied and any(tuple((t.code, t.unit) for t in r.content.targets) != tuple(UNITS.items())
                          for r in batch):
            continue
        if all(r.content.note == _week_note(i+1, varied) and r.content.title == first.title
               and r.content.day - first.day == timedelta(days=i)
               for i, r in enumerate(batch)):
            yield batch


def store_week(owner, case_id, title, days, control):
    """Write the seven verified daily snapshots under one lock without touching drafts."""
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 100 or not title.strip().isprintable():
        raise ValueError("Hafta başlığı 1–100 yazdırılabilir karakter olmalı.")
    varied = len({targets for _, _, targets in days}) > 1
    plans = [Plan(day=day, title=title.strip(), entries=entries, targets=targets, note=_week_note(i, varied))
             for i, (day, entries, targets) in enumerate(days, 1)]
    if len(plans) != 7 or any(p.day - plans[0].day != timedelta(days=i) for i, p in enumerate(plans)):
        raise ValueError("Yedi ardışık gün gerekli.")
    with _access(owner, case_id, True) as (db, rows, _):
        control.check()
        for batch in weeks(rows):
            if batch[0].case_id == case_id and [r.content for r in batch] == plans:
                return batch[0].id, False
        created = datetime.now(timezone.utc)
        if any(row.created == created for row in rows):
            raise ValueError("Kayıt zamanı çakıştı. Yeniden dene.")
        batch = [Record(case_id=case_id, content=p, created=created) for p in plans]
        for record in batch:
            control.check()
            insert(db, owner, record)
        control.check()
        return batch[0].id, True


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
    with _access(owner, case_id, True) as (db, rows, _):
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
