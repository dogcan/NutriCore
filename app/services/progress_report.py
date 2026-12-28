"""Read a saved progress report in one SQLite snapshot."""
from app.clinical.laboratory import evaluate
from app.database import clients
from app.database.client_schema import history
from app.database.workspace import read_all
from app.engine.daily import analyze_day
from app.services.desktop_plan import nutrient_row, target_rows
from app.services.followup import daily_visits, measurement_row


class ReportError(ValueError):
    """Report-specific messages safe to display in the desktop client."""


def build(owner, expected):
    with clients.database() as db:
        version, = db.execute("PRAGMA user_version").fetchone()
        if version < 2:
            raise ReportError("Gelişim raporu için v2 veya v3 gerekli.")
        revisions = history(db, owner)
        if revisions[-1][0] != expected:
            raise clients.RevisionConflict("Vaka değişti. Kaydı yeniden aç.")
        records = read_all(db, owner) if version == 3 else []

    visits = daily_visits([case for _, case in revisions])
    links = {token: dict(visit=case.day.isoformat(), revision=i)
             for i, (token, case) in enumerate(revisions, 1)}
    latest = {case.day: links[token]["revision"] for token, case in revisions}
    plans, labs = {}, []
    for row in records:
        if row.case_id not in links:
            raise ReportError("Arşiv kaydının vaka sürümü bulunamadı.")
        link = links[row.case_id]
        content = row.content
        if content.kind == "plan":
            plans[row.series] = row
        elif content.kind == "lab":
            labs.append({**evaluate(content.data), **link})

    return dict(name=visits[-1].name, client=owner, workspace=version == 3,
                rows=[dict(measurement_row(c), revision=latest[c.day]) for c in visits],
                plans=[plan_summary(r, links[r.case_id]) for r in
                       sorted(plans.values(), key=lambda r: r.content.day)],
                labs=sorted(labs, key=lambda lab: lab["date"]))


def plan_summary(row, link):
    plan = row.content
    day = analyze_day(plan.entries)
    targets = target_rows(day, plan.targets)
    return dict(**link, title=plan.title, date=plan.day.isoformat(), version=row.revision,
                nutrients=[nutrient_row(n) for n in day.nutrients], targets=targets)
