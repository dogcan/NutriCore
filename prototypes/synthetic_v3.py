"""Build only synthetic v3 databases for isolated prototype checks."""
from datetime import timedelta

from app.database import client_schema as schema, workspace
from app.models.case import Case
from app.models.workspace import Measurement, Record, identifier
from prototypes import portable


def seed(folder, days, *, name=None):
    source = folder / "clients.sqlite3"
    source.touch(exist_ok=False)
    _, (_, raw), (_, plan), (_, lab), _ = portable.sample()
    case = Case.model_validate_json(raw)
    if name is not None:
        case = case.revise(name=name)
    plan = Record.model_validate_json(plan).content
    lab = Record.model_validate_json(lab).content
    owner, other = identifier(), identifier()
    with schema.connection(source, writable=True) as db:
        schema.create_tables(db, 3)
        db.execute("PRAGMA user_version=3")
        for key in (owner, other):
            db.execute("INSERT INTO clients VALUES(?)", (key,))
        schema.append_revision(db, other, 1, case)
        prior = None
        for i in range(days):
            day = case.day + timedelta(days=i)
            token = schema.append_revision(db, owner, i+1, case.revise(day=day))
            series, previous = identifier(), None
            for version in range(1, 10):
                content = plan.model_copy(update=dict(day=day, source_id=previous))
                row = Record(case_id=token, series=series, revision=version, content=content)
                workspace.insert(db, owner, row)
                previous = row.id
            data = dict(lab.data, date=day.isoformat())
            if prior:
                data.update(same=True, previous=lab.data["value"],
                            prior_date=(day-timedelta(days=1)).isoformat())
            row = Record(case_id=token, content=Measurement(data=data, prior_id=prior))
            workspace.insert(db, owner, row)
            prior = row.id
    return source, owner, token
