"""Exact SQLite schemas and protected case revisions for fictional clients."""
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3
from uuid import UUID, uuid4

from app.database.protection import protect
from app.models.case import Case

APP_ID = 0x4E434C49
SCHEMA = "CREATE TABLE records(id TEXT PRIMARY KEY NOT NULL, payload BLOB NOT NULL)"
SCHEMAS = {
    1: (SCHEMA,),
    2: (
        "CREATE TABLE clients(id TEXT PRIMARY KEY NOT NULL)",
        """CREATE TABLE case_revisions(
            id TEXT PRIMARY KEY NOT NULL,
            client_id TEXT NOT NULL REFERENCES clients(id) ON DELETE RESTRICT,
            revision INTEGER NOT NULL CHECK(typeof(revision)='integer' AND revision >= 1),
            payload BLOB NOT NULL CHECK(typeof(payload)='blob'),
            UNIQUE(client_id, revision),
            UNIQUE(client_id, id)
        )""",
    ),
}
WORKSPACE = """CREATE TABLE workspace_records(
    client_id TEXT NOT NULL,
    case_id TEXT NOT NULL,
    id TEXT NOT NULL,
    series TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK(typeof(revision)='integer' AND revision >= 1),
    payload BLOB NOT NULL CHECK(typeof(payload)='blob'),
    PRIMARY KEY(client_id, id),
    UNIQUE(client_id, series, revision),
    FOREIGN KEY(client_id, case_id) REFERENCES case_revisions(client_id, id) ON DELETE RESTRICT
)"""
SCHEMAS[3] = (*SCHEMAS[2], WORKSPACE)
PREFIX = b"NutriCore.case.v1:"


def validate_id(key):
    if not isinstance(key, str) or UUID(key, version=4).hex != key:
        raise ValueError("Geçersiz danışan veya sürüm kimliği.")


def decode(payload, prefix=PREFIX):
    raw = protect(payload, decrypt=True)
    if not raw.startswith(prefix):
        raise ValueError("Vaka biçimi veya sahibi doğrulanamadı.")
    return Case.model_validate_json(raw[len(prefix):])


def revision_prefix(key, token, number):
    validate_id(key)
    validate_id(token)
    return f"NutriCore.case.v2:{key}:{token}:{number}:".encode("ascii")


def append_revision(db, key, number, case):
    token = uuid4().hex
    raw = case.model_dump_json().encode()
    Case.model_validate_json(raw)
    payload = protect(revision_prefix(key, token, number) + raw)
    db.execute("INSERT INTO case_revisions(id, client_id, revision, payload) VALUES(?,?,?,?)",
               (token, key, number, payload))
    return token


def history(db, key):
    validate_id(key)
    rows = db.execute("""SELECT id, revision, payload FROM case_revisions
                         WHERE client_id=? ORDER BY revision""", (key,))
    result = []
    for expected, (token, number, payload) in enumerate(rows, 1):
        if expected != number:
            raise ValueError("Eksik vaka sürümü.")
        result.append((token, decode(payload, revision_prefix(key, token, number))))
    if not result:
        raise ValueError("Danışanın vaka kaydı bulunamadı.")
    return result


@contextmanager
def connection(path, *, writable=False):
    mode = "rw" if writable else "ro"
    uri = Path(path).resolve().as_uri() + "?mode=" + mode
    with closing(sqlite3.connect(uri, uri=True)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE" if writable else "BEGIN")
        yield db


def create_tables(db, version):
    db.execute(f"PRAGMA application_id={APP_ID}")
    for statement in SCHEMAS[version]:
        db.execute(statement)


def check_schema(db):
    version, = db.execute("PRAGMA user_version").fetchone()
    actual = db.execute("SELECT sql FROM sqlite_schema WHERE name NOT GLOB 'sqlite_*' ORDER BY name").fetchall()
    if (db.execute("PRAGMA application_id").fetchone() != (APP_ID,)
            or version not in SCHEMAS
            or sorted(row[0] for row in actual) != sorted(SCHEMAS[version])):
        raise ValueError("Danışan dosyasının kimliği, sürümü veya şeması uyumsuz.")
    return version


def verify_contents(db, version):
    """Validate every revision, including older revisions omitted by the UI."""
    if (db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
            or db.execute("PRAGMA foreign_key_check").fetchone() is not None):
        raise ValueError("Danışan veritabanı bütünlük kontrolü başarısız.")
    if version == 1:
        result = {}
        for key, payload in db.execute("SELECT id, payload FROM records ORDER BY rowid"):
            validate_id(key)
            result[key] = [(None, decode(payload))]
        return result
    cases = {key: history(db, key) for key, in db.execute("SELECT id FROM clients ORDER BY rowid")}
    if version == 3:
        from app.database.workspace import read_all
        return cases, {key: read_all(db, key) for key in cases}
    return cases
