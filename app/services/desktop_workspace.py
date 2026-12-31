"""Desktop DTOs. Client-supplied totals and nutrients are never persisted."""
from app.clinical.laboratory import evaluate, stamp
from app.models.workspace import EmptyMeal, Plan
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
    # Snapshot indices always refer to the compact list of populated entries.
    for empty in plan.empty_meals:
        meals.insert(empty.position, dict(name=empty.name, at=empty.at, lines=[]))
    return {**summary(row), "meals": meals}


def handle(payload):
    action = payload["action"]
    owner, case = payload["client"], payload["case"]
    if action in ("lab_list", "plan_list", "plan_open", "plan_changes", "plan_week", "plan_week_purchase"):
        rows = workspace.records(owner, case)
        if action == "plan_changes":
            from app.services.plan_changes import previous_changes
            return previous_changes(rows, workspace.find(rows, payload["id"], ("plan",)))
        if action == "lab_list":
            return [dict(id=r.id, **evaluate(r.content.data)) for r in reversed(rows)
                    if r.content.kind == "lab"]
        if action == "plan_list":
            weeks = {r.id: batch[0].id for batch in workspace.weeks(rows) for r in batch}
            return [dict(summary(r), week=weeks[r.id]) if r.id in weeks else summary(r)
                    for r in reversed(rows) if r.content.kind != "lab"]
        if action in ("plan_week", "plan_week_purchase"):
            from app.services.desktop_week import archived, purchase
            for batch in workspace.weeks(rows):
                if batch[0].id == payload["id"]:
                    if action == "plan_week_purchase":
                        days = ((r.content.day, r.content.entries) for r in batch)
                        return purchase(days, payload.get("basis"))
                    return archived(batch)
            raise ValueError("Bu danışanda eksiksiz hafta kaydı bulunamadı.")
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
    kind = payload.get("kind", "plan")
    empty = []
    if kind == "draft":
        filled = []
        for index, meal in enumerate(payload["meals"]):
            if meal["lines"] == []:
                empty.append(EmptyMeal(position=index, name=meal["name"], at=meal["at"]))
            else:
                filled.append(meal)
        payload = {**payload, "meals": filled}
    entries = resolve_entries(payload)
    plan = Plan(day=stamp(payload["date"]), title=payload["title"].strip(),
                note=payload.get("note", ""), kind=kind, empty_meals=tuple(empty),
                entries=entries, source_id=source, targets=targets if entries else ())
    record = workspace.store_plan(owner, case, plan, base=payload.get("base"),
                                  clear_draft=payload.get("clearDraft"))
    return opened(record)
