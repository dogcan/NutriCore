"""Explicit storage for fictional clients, separate from the food catalog."""
from contextlib import contextmanager
from uuid import uuid4

from pydantic import TypeAdapter

from app.database import catalog
from app.database.client_schema import (
    APP_ID, PREFIX, SCHEMA, append_revision, check_schema, connection, create_tables,
    decode, history, validate_id,
)
from app.database.protection import protect
from app.models.case import Case

FULL = b"NutriCore.client.v3:"
ARCHIVE = b"NutriCore.history.v2:"
CASES = TypeAdapter(list[Case])


class RevisionConflict(ValueError):
    """The active form no longer represents the latest stored revision."""


@contextmanager
def database(create=False, writable=False):
    path = catalog.ROOT / "clients.sqlite3"
    fresh = False
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            path.touch(exist_ok=False)
            fresh = True
        except FileExistsError:
            pass
    with connection(path, writable=writable) as db:
        if fresh:
            create_tables(db, 1)
            db.execute("PRAGMA user_version=1")
        check_schema(db)
        yield db


def _version(db):
    return db.execute("PRAGMA user_version").fetchone()[0]


def save_versioned(case, *, client_id=None):
    key = uuid4().hex if client_id is None else client_id
    validate_id(key)
    raw = case.model_dump_json().encode()
    Case.model_validate_json(raw)
    # A first DPAPI failure must not leave an empty, unversioned file behind.
    initial = None if (catalog.ROOT / "clients.sqlite3").exists() else protect(PREFIX + raw)
    with database(create=True, writable=True) as db:
        if _version(db) == 1:
            db.execute("INSERT INTO records VALUES(?, ?)", (key, initial or protect(PREFIX + raw)))
            return key, None
        db.execute("INSERT INTO clients(id) VALUES(?)", (key,))
        return key, append_revision(db, key, 1, case)


def save(case, *, client_id=None):
    return save_versioned(case, client_id=client_id)[0]


def versions(key, expected):
    """Read one consistent history, only for the client and revision on screen."""
    with database() as db:
        if _version(db) < 2:
            raise ValueError("Danışan takibi için v2 veya v3 gerekli.")
        rows = history(db, key)
        if rows[-1][0] != expected:
            raise RevisionConflict("Vaka değişti. Taslağı koru ve kaydı yeniden aç.")
        return [case for _, case in rows]


def revise(key, expected, case):
    with database(writable=True) as db:
        if _version(db) < 2:
            raise ValueError("Vaka güncelleme için danışan şeması v2 gerekli.")
        previous = history(db, key)
        if previous[-1][0] != expected:
            raise RevisionConflict("Vaka değişti. Taslağı koru ve kaydı yeniden aç.")
        return append_revision(db, key, len(previous) + 1, case)


def readable(payload):
    try:
        return decode(payload)
    except (ValueError, TypeError, OSError):
        return None


def entries():
    """Latest (client ID, revision ID, case). V1 snapshots have no revision ID."""
    if not (catalog.ROOT / "clients.sqlite3").exists():
        return []
    with database() as db:
        if _version(db) == 1:
            return [(key, None, readable(payload)) for key, payload in
                    db.execute("SELECT id, payload FROM records ORDER BY rowid DESC")]
        rows = []
        for key, in db.execute("SELECT id FROM clients ORDER BY rowid DESC"):
            try:
                token, case = history(db, key)[-1]
            except (ValueError, TypeError, OSError):
                token, case = None, None
            rows.append((key, token, case))
        return rows


def load_version(key, token):
    """Read the exact source of an edit, including for a separate copy after a conflict."""
    validate_id(key)
    with database() as db:
        if _version(db) == 1:
            row = db.execute("SELECT payload FROM records WHERE id=?", (key,)).fetchone()
            return decode(row[0]) if row and token is None else None
        return next((case for revision, case in history(db, key) if revision == token), None)


def records():
    return [(key, case) for key, _, case in entries()]


def remove(key, *, expected=None):
    with database(writable=True) as db:
        if _version(db) == 1:
            count = db.execute("DELETE FROM records WHERE id=?", (key,)).rowcount
        else:
            if history(db, key)[-1][0] != expected:
                raise RevisionConflict("Vaka değişti. Silmeden önce listeyi yenile.")
            if _version(db) == 3:
                db.execute("DELETE FROM workspace_records WHERE client_id=?", (key,))
            db.execute("DELETE FROM case_revisions WHERE client_id=?", (key,))
            count = db.execute("DELETE FROM clients WHERE id=?", (key,)).rowcount
        if count != 1:
            raise ValueError("Kayıt bulunamadı.")


def supports_workspace():
    if not (catalog.ROOT / "clients.sqlite3").is_file():
        return False
    with database() as db:
        return _version(db) == 3


def _archive(payload):
    raw = protect(payload, decrypt=True)
    if raw.startswith(FULL):
        from app.models.workspace import Archive
        archive = Archive.model_validate_json(raw[len(FULL):])
        return archive.cases, archive
    if raw.startswith(ARCHIVE):
        cases = CASES.validate_json(raw[len(ARCHIVE):])
        if cases:
            return cases, None
    elif raw.startswith(PREFIX):
        return [Case.model_validate_json(raw[len(PREFIX):])], None
    raise ValueError("Geçersiz vaka yedeği.")


def backup(key):
    archive = None
    with database() as db:
        if _version(db) == 1:
            row = db.execute("SELECT payload FROM records WHERE id=?", (key,)).fetchone()
            if not row:
                raise ValueError("Kayıt bulunamadı.")
            payload = row[0]
            cases = [decode(payload)]
        else:
            versions = history(db, key)
            cases = [case for _, case in versions]
            if _version(db) == 3:
                from app.database.workspace import read_all
                from app.models.workspace import Archive
                archive = Archive(cases=cases, tokens=[v[0] for v in versions], records=read_all(db, key))
                payload = protect(FULL + archive.model_dump_json().encode())
            else:
                payload = protect(ARCHIVE + CASES.dump_json(cases))
    root = catalog.ROOT / "case_backups"
    root.mkdir(exist_ok=True)
    path = root / (uuid4().hex + ".backup")
    with path.open("xb") as stream:
        stream.write(payload)
    if _archive(path.read_bytes()) != (cases, archive):
        raise ValueError("Yedek doğrulanamadı.")
    return path


def backups():
    rows = []
    for path in sorted((catalog.ROOT / "case_backups").glob("*.backup")):
        if path.is_file() and not path.is_symlink():
            try:
                case = _archive(path.read_bytes())[0][-1]
            except (ValueError, TypeError, OSError):
                case = None
            rows.append((path, case))
    return rows


def restore_history(path):
    """Import one protected archive into v2 or v3 with fresh owner and revision IDs."""
    if path.parent != catalog.ROOT / "case_backups" or path.is_symlink():
        raise ValueError("Geçersiz yedek yolu.")
    cases, archive = _archive(path.read_bytes())
    key = uuid4().hex
    with database(writable=True) as db:
        if _version(db) < 2:
            raise ValueError("Geçmişi geri yüklemek için danışan şeması v2 gerekli.")
        db.execute("INSERT INTO clients(id) VALUES(?)", (key,))
        tokens = [append_revision(db, key, number, case) for number, case in enumerate(cases, 1)]
        if archive:
            if _version(db) != 3:
                raise ValueError("Bu yedek için v3 dosyası gerekli.")
            from app.database.workspace import import_records
            import_records(db, key, archive, tokens)
        if [case for _, case in history(db, key)] != cases:
            raise ValueError("Yüklenen geçmiş yedekle eşleşmiyor.")
    return key
