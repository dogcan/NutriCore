"""Explicit snapshots of fictional cases, separate from the food catalog."""
from contextlib import closing, contextmanager
import ctypes as ct
import sqlite3
from uuid import uuid4

from app.database import catalog
from app.models.case import Case

APP_ID = 0x4E434C49
SCHEMA = "CREATE TABLE records(id TEXT PRIMARY KEY NOT NULL, payload BLOB NOT NULL)"
PREFIX = b"NutriCore.case.v1:"


class Blob(ct.Structure):
    _fields_ = [("size", ct.c_uint32), ("data", ct.c_void_p)]


def protect(data, *, decrypt=False):
    """Windows current-user DPAPI, no UI and no machine-wide fallback."""
    if not hasattr(ct, "WinDLL"):
        raise ValueError("Kayıtlar Windows kullanıcı profili gerektirir.")
    api = ct.WinDLL("crypt32", use_last_error=True)
    call = api.CryptUnprotectData if decrypt else api.CryptProtectData
    call.argtypes = [ct.POINTER(Blob), ct.c_void_p, ct.POINTER(Blob), ct.c_void_p,
                     ct.c_void_p, ct.c_uint32, ct.POINTER(Blob)]
    call.restype = ct.c_int
    free = ct.WinDLL("kernel32").LocalFree
    free.argtypes = [ct.c_void_p]
    free.restype = ct.c_void_p
    raw = ct.create_string_buffer(data)
    source = Blob(len(data), ct.addressof(raw))
    result = Blob()
    if not call(ct.byref(source), None, None, None, None, 1, ct.byref(result)):
        raise ValueError("Kayıt korunamadı veya bu Windows profilinde açılamadı.")
    try:
        return ct.string_at(result.data, result.size)
    finally:
        free(result.data)


def decode(payload):
    raw = protect(payload, decrypt=True)
    if not raw.startswith(PREFIX):
        raise ValueError("Bilinmeyen vaka biçimi.")
    return Case.model_validate_json(raw[len(PREFIX):])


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
    mode = "rw" if writable else "ro"
    with closing(sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True)) as db, db:
        db.execute("PRAGMA trusted_schema=OFF")
        if writable:
            db.execute("BEGIN IMMEDIATE")
        if fresh:
            db.execute(SCHEMA)
            db.execute(f"PRAGMA application_id={APP_ID}")
            db.execute("PRAGMA user_version=1")
        if (db.execute("PRAGMA application_id").fetchone() != (APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)
                or db.execute("SELECT sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'").fetchall()
                != [(SCHEMA,)]):
            raise ValueError("Danışan dosyasının kimliği, sürümü veya şeması uyumsuz.")
        yield db


def save(case):
    raw = case.model_dump_json().encode()
    Case.model_validate_json(raw)
    payload = protect(PREFIX + raw)
    key = uuid4().hex
    with database(create=True, writable=True) as db:
        db.execute("INSERT INTO records VALUES(?, ?)", (key, payload))
    return key


def readable(payload):
    try:
        return decode(payload)
    except (ValueError, TypeError, OSError):
        return None


def records():
    if not (catalog.ROOT / "clients.sqlite3").exists():
        return []
    with database() as db:
        return [(key, readable(payload)) for key, payload in
                db.execute("SELECT id, payload FROM records ORDER BY rowid DESC")]


def remove(key):
    with database(writable=True) as db:
        if db.execute("DELETE FROM records WHERE id=?", (key,)).rowcount != 1:
            raise ValueError("Kayıt bulunamadı.")


def backup(key):
    with database() as db:
        row = db.execute("SELECT payload FROM records WHERE id=?", (key,)).fetchone()
    if not row:
        raise ValueError("Kayıt bulunamadı.")
    decode(row[0])
    root = catalog.ROOT / "case_backups"
    root.mkdir(exist_ok=True)
    path = root / (uuid4().hex + ".backup")
    with path.open("xb") as stream:
        stream.write(row[0])
    return path


def backups():
    rows = []
    for path in sorted((catalog.ROOT / "case_backups").glob("*.backup")):
        if path.is_file() and not path.is_symlink():
            try:
                case = readable(path.read_bytes())
            except OSError:
                case = None
            rows.append((path, case))
    return rows
