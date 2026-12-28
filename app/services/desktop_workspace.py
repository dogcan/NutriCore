"""Desktop DTOs. Client-supplied totals and nutrients are never persisted."""
from app.clinical.laboratory import evaluate, stamp
from app.models.workspace import Plan
from app.services import workspace
from app.services.desktop_plan import resolve_entries


def summary(row):
    plan = row.content
    return dict(id=row.id, series=row.series, version=row.revision, case=row.case_id,
                created=row.created.isoformat(), kind=plan.kind, date=plan.day.isoformat(),
                title=plan.title, note=plan.note, source=plan.source_id)


def opened(row, refresh=False):
    meals = []
    plan = workspace.refresh_plan(row.content) if refresh else row.content
    for i, entry in enumerate(plan.entries):
        lines = [dict(name=line.item.label, grams=str(line.grams), original=line.item.source,
                      snapshot=dict(id=row.id, meal=i, line=j, refresh=refresh,
                                    recipeRevision=line.item.recipe_revision))
                 for j, line in enumerate(entry.lines)]
        meals.append(dict(name=entry.name, at=entry.at, lines=lines))
    return {**summary(row), "meals": meals}


def handle(payload):
    action = payload["action"]
    owner, case = payload["client"], payload["case"]
    if action in ("lab_list", "plan_list", "plan_open", "plan_changes"):
        rows = workspace.records(owner, case)
        if action == "plan_changes":
            from app.services.plan_changes import previous_changes
            return previous_changes(rows, workspace.find(rows, payload["id"], ("plan",)))
        if action == "lab_list":
            return [dict(id=r.id, **evaluate(r.content.data)) for r in reversed(rows)
                    if r.content.kind == "lab"]
        if action == "plan_list":
            return [summary(r) for r in reversed(rows) if r.content.kind != "lab"]
        return opened(workspace.find(rows, payload["id"]), payload.get("refresh") is True)
    if payload.get("confirmed") is not True:
        raise ValueError("Kayıt onayı gerekli.")
    if action == "lab_save":
        row, result = workspace.store_lab(owner, case, payload["scenario"], payload.get("prior"))
        return dict(id=row.id, **result)
    if action == "plan_restore":
        return opened(workspace.restore(owner, case, payload["id"], payload["base"]))
    source = payload.get("source")
    targets = ()
    if source:
        targets = workspace.find(workspace.records(owner, case), source).content.targets
    plan = Plan(day=stamp(payload["date"]), title=payload["title"].strip(),
                note=payload.get("note", ""), kind=payload.get("kind", "plan"),
                entries=resolve_entries(payload), source_id=source, targets=targets)
    record = workspace.store_plan(owner, case, plan, base=payload.get("base"),
                                  clear_draft=payload.get("clearDraft"))
    return opened(record)
