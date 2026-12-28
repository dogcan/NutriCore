"""Protected rows scoped to a client and a specific version of that client's case."""
from app.database.client_schema import validate_id
from app.database.protection import protect
from app.models.workspace import Record, identifier


def prefix(owner):
    validate_id(owner)
    return f"NutriCore.workspace.v3:{owner}:".encode("ascii")


def insert(db, owner, record):
    raw = record.model_dump_json().encode()
    if Record.model_validate_json(raw) != record:
        raise ValueError("Kayıt doğrulanamadı.")
    db.execute("INSERT INTO workspace_records VALUES(?,?,?,?,?,?)",
               (owner, record.case_id, record.id, record.series, record.revision,
                protect(prefix(owner) + raw)))


def read_all(db, owner):
    header = prefix(owner)
    result = []
    series = {}
    for case, key, group, number, payload in db.execute(
        """SELECT case_id,id,series,revision,payload FROM workspace_records
           WHERE client_id=? ORDER BY rowid""", (owner,)
    ):
        raw = protect(payload, decrypt=True)
        if not raw.startswith(header):
            raise ValueError("Kayıt sahibi doğrulanamadı.")
        row = Record.model_validate_json(raw[len(header):])
        validate_id(key)
        validate_id(group)
        if (row.case_id, row.id, row.series, row.revision) != (case, key, group, number):
            raise ValueError("Kayıt kimliği veya sürümü uyumsuz.")
        previous = series.get(group)
        if number != (previous.revision + 1 if previous else 1):
            raise ValueError("Kayıt geçmişi eksik.")
        if previous and (previous.content.kind != "plan" or row.content.kind != "plan"
                         or previous.content.day != row.content.day):
            raise ValueError("Plan serisi uyumsuz.")
        series[group] = row
        result.append(row)
    return result


def import_records(db, owner, archive, tokens):
    cases = dict(zip(archive.tokens, tokens, strict=True))
    groups = {r.series: identifier() for r in archive.records}
    keys = {r.id: identifier() for r in archive.records}
    expected = []
    for row in archive.records:
        field = "prior_id" if row.content.kind == "lab" else "source_id"
        content = row.content.model_copy(update={field: keys.get(getattr(row.content, field))})
        new = row.model_copy(update=dict(id=keys[row.id], series=groups[row.series],
                                         case_id=cases[row.case_id], content=content))
        insert(db, owner, new)
        expected.append(new)
    if read_all(db, owner) != expected:
        raise ValueError("Çalışma geçmişi doğrulanamadı.")
