"""Opt-in daily desktop snapshots. No password or plaintext client data is stored."""
from contextlib import contextmanager
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from uuid import uuid4

from app.database import catalog, client_migrations
from app.database.protection import protect

KEEP = 7
PREFIX = b"NutriCore.daily.v1:"


def folder():
    base = catalog.ROOT / "daily"
    if base.is_symlink() or base.is_junction():
        raise ValueError
    return base


def regular(path):
    if path.is_symlink() or path.is_junction() or path.stat().st_nlink != 1 or not path.is_file():
        raise ValueError
    return path


def digest(path):
    with regular(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@contextmanager
def exclusive(base):
    import msvcrt

    base.mkdir(exist_ok=True, parents=True)
    path = base / "snapshot.lock"
    if path.exists() or path.is_symlink():
        regular(path)
    with path.open("a+b") as stream:
        stream.seek(0)
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def load(base):
    path = base / "policy.bin"
    if not path.exists() and not path.is_symlink():
        return False, []
    if regular(path).stat().st_size > 16384:
        raise ValueError
    raw = protect(path.read_bytes(), decrypt=True)
    if not raw.startswith(PREFIX):
        raise ValueError
    enabled, entries = json.loads(raw[len(PREFIX):])
    if type(enabled) is not bool or not isinstance(entries, list) or len(entries) > KEEP:
        raise ValueError
    for day, name, checksum in entries:
        if (date.fromisoformat(day).isoformat() != day
                or not re.fullmatch(r"[a-f0-9]{32}\.sqlite3", name)
                or not re.fullmatch(r"[a-f0-9]{64}", checksum)):
            raise ValueError
    return enabled, entries


def store(base, enabled, entries):
    raw = protect(PREFIX + json.dumps([enabled, entries]).encode())
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        path = Path(tmp) / "policy"
        with path.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(path, base / "policy.bin")


def available(path, expected):
    try:
        return digest(path) == expected
    except (OSError, ValueError):
        return False


def status():
    base = folder()
    enabled, entries = load(base)
    return {"enabled": enabled, "keep": KEEP, "copies": [
        {"day": day, "id": name, "available": available(base / name, checksum)}
        for day, name, checksum in entries]}


def set_enabled(enabled):
    base = folder()
    with exclusive(base):
        _, entries = load(base)
        store(base, enabled, entries)
    return status()


def after_save():
    base = folder()
    if not load(base)[0]:
        return
    with exclusive(base):
        enabled, entries = load(base)
        if not enabled:
            return
        today = date.today().isoformat()
        if entries and entries[0][0] == today:
            if digest(base / entries[0][1]) != entries[0][2]:
                raise ValueError
            return
        source = regular(catalog.ROOT / "clients.sqlite3")
        target = base / (uuid4().hex + ".sqlite3")
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            staged = Path(tmp) / "snapshot.sqlite3"
            client_migrations.backup_database(source, staged)
            checksum = digest(staged)
            os.rename(staged, target)
        updated = [[today, target.name, checksum], *entries]
        # Commit the new index before retiring any previous copy.
        store(base, True, updated[:KEEP])
        for _, name, expected in updated[KEEP:]:
            expired = base / name
            if digest(expired) != expected:
                raise ValueError
            client_migrations._paths(expired)
            expired.unlink()


def extract(identifier, target):
    base = folder()
    with exclusive(base):
        _, entries = load(base)
        for _, name, expected in entries:
            if identifier != name:
                continue
            source = base / name
            if digest(source) != expected:
                raise ValueError
            client_migrations._paths(source, target)
            with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
                staged = Path(tmp) / "copy.sqlite3"
                client_migrations.restore_database(source, staged)
                if digest(source) != expected:
                    raise ValueError
                client_migrations._paths(source, target)
                os.rename(staged, target)
            return
        raise ValueError
