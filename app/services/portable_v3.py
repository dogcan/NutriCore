"""Experimental offline transfer preserving the original SQLite schema version."""
import hashlib
import os
from pathlib import Path
import tempfile

from app.database import client_schema as schema
from app.database.client_migrations import _paths
from app.database.workspace import insert
from app.models.workspace import Archive
from app.services.workspace import lab_result
from app.database.portable_frames import FINAL, INVALID, MESSAGE, read_frames, write_frames

PREFIX = b"NC-V3-TEST\x01\x01"
MODEL = b'{"schema":3,"model":"prototype-1"}'
MODELS = {1: b'{"schema":1,"model":"snapshot-1"}',
          2: b'{"schema":2,"model":"history-1"}', 3: MODEL}
MAX_OWNER = 8 * 1024 * 1024
MAX_FILE = 32 * 1024 * 1024
MAX_CLIENTS = 256
# Separate limits for DPAPI-protected SQLite blobs, including protection overhead.
MAX_DB_OWNER = 16 * 1024 * 1024
MAX_DB_TOTAL = 64 * 1024 * 1024


class Client(Archive):
    owner: str


class Snapshot(list[Client]):
    """Carry the authenticated schema even for an empty database."""

    def __init__(self, version, clients=()):
        super().__init__(clients)
        self.version = version

    def __getitem__(self, index):
        value = super().__getitem__(index)
        return Snapshot(self.version, value) if isinstance(index, slice) else value


def validate(clients):
    if len(clients) > MAX_CLIENTS:
        raise ValueError(INVALID)
    owners, tokens = set(), set()
    for client in clients:
        schema.validate_id(client.owner)
        if clients.version < 3 and client.records:
            raise ValueError(INVALID)
        # v1 has no revision column. The sole token is the owner ID on the wire.
        if clients.version == 1 and client.tokens != [client.owner]:
            raise ValueError(INVALID)
        if client.owner in owners or tokens.intersection(client.tokens):
            raise ValueError(INVALID)
        owners.add(client.owner)
        for token in client.tokens:
            schema.validate_id(token)
        tokens.update(client.tokens)
        seen, heads = {}, {}
        for row in client.records:
            schema.validate_id(row.id)
            schema.validate_id(row.series)
            previous = heads.get(row.series)
            if row.id in seen or row.revision != (previous.revision + 1 if previous else 1):
                raise ValueError(INVALID)
            item = row.content
            if previous and (item.kind != "plan" or previous.content.kind != "plan"
                             or item.day != previous.content.day):
                raise ValueError(INVALID)
            if item.kind == "lab":
                if item.prior_id is not None:
                    prior = seen.get(item.prior_id)
                    if not prior or prior.content.kind != "lab":
                        raise ValueError(INVALID)
                    if lab_result([prior], item.data, item.prior_id)[0] != item.data:
                        raise ValueError(INVALID)
            elif item.source_id is not None:
                source = seen.get(item.source_id)
                if not source or source.content.kind not in ("plan", "meal"):
                    raise ValueError(INVALID)
            seen[row.id] = heads[row.series] = row


def checked_paths(source, target):
    # The shared migration helper resolves source paths before returning them.
    if Path(source).is_symlink():
        raise ValueError(INVALID)
    return _paths(source, target)


def same_content(left, right):
    # Model equality alone can hide precision or offset representation changes.
    return left.version == right.version and len(left) == len(right) and all(
        a.model_dump_json() == b.model_dump_json() for a, b in zip(left, right)
    )


def check_source_size(db, version):
    total = 0
    query = {1: "SELECT length(payload) FROM records",
             2: "SELECT SUM(length(payload)) FROM case_revisions GROUP BY client_id",
             3: """
        SELECT SUM(bytes) FROM (
            SELECT client_id, length(payload) AS bytes FROM case_revisions
            UNION ALL
            SELECT client_id, length(payload) AS bytes FROM workspace_records
        ) GROUP BY client_id
    """}
    for (size,) in db.execute(query[version]):
        total += size
        if size > MAX_DB_OWNER or total > MAX_DB_TOTAL:
            raise ValueError("Korumalı kayıtlar prototip boyut sınırını aşıyor.")


def snapshot(path):
    with schema.connection(path) as db:
        version = schema.check_schema(db)
        count = "SELECT COUNT(*) FROM records" if version == 1 else "SELECT COUNT(*) FROM clients"
        if db.execute(count).fetchone()[0] > MAX_CLIENTS:
            raise ValueError(INVALID)
        check_source_size(db, version)
        contents = schema.verify_contents(db, version)
        cases, records = contents if version == 3 else (contents, {})
    clients = Snapshot(version, (
        Client(owner=key, cases=[c for _, c in history],
               tokens=[key] if version == 1 else [t for t, _ in history],
               records=records[key] if version == 3 else [])
        for key, history in cases.items()
    ))
    validate(clients)
    return clients


def counts(clients):
    return len(clients), sum(len(c.cases) for c in clients), sum(len(c.records) for c in clients)


def footer(clients):
    return b"%d,%d,%d" % counts(clients)


def frames(clients):
    yield MESSAGE, MODELS[clients.version]
    for client in clients:
        yield MESSAGE, client.model_dump_json().encode()
    yield FINAL, footer(clients)


def read(path, password):
    parts = read_frames(path, password, PREFIX, MAX_OWNER, MAX_FILE, MAX_CLIENTS + 2)
    version = next((v for v, model in MODELS.items() if parts[0] == (MESSAGE, model)), None)
    if version is None:
        raise ValueError(INVALID)
    try:
        clients = Snapshot(version)
        end = parts.pop()
        parts.reverse()
        parts.pop()  # Already checked the model header.
        while parts:
            _, data = parts.pop()
            client = Client.model_validate_json(data)
            if client.model_dump_json().encode() != data:
                raise ValueError(INVALID)
            clients.append(client)
        validate(clients)
        if end != (FINAL, footer(clients)):
            raise ValueError(INVALID)
        return clients
    except (ValueError, KeyError, TypeError, ArithmeticError):
        raise ValueError(INVALID) from None


def content_digests(clients):
    return [MODELS[clients.version]] + [
        hashlib.sha256(c.model_dump_json().encode()).digest() for c in clients]


def fingerprint(clients):
    return hashlib.sha256(b"".join(content_digests(clients))).hexdigest()


def publish(temp, target):
    # Only Windows rename rejects an existing file instead of replacing it.
    if os.name == "nt":
        os.rename(temp, target)
    else:
        os.link(temp, target)


def export(source, target, password):
    source, target = checked_paths(source, target)
    expected = []

    def source_frames():
        # write_frames derives the key before this generator loads the database.
        clients = snapshot(source)
        expected.extend(content_digests(clients))
        yield from frames(clients)

    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".nutricore-partial-") as folder:
        temp = Path(folder) / "archive"
        with temp.open("xb") as stream:
            write_frames(stream, password, PREFIX, source_frames(), MAX_OWNER, MAX_FILE)
            stream.flush()
            os.fsync(stream.fileno())
        clients = read(temp, password)
        if content_digests(clients) != expected:
            raise ValueError(INVALID)
        checked_paths(source, target)
        publish(temp, target)
    return counts(clients)


def restore(source, target, password, *, expected=None, expected_fingerprint=None):
    source, target = checked_paths(source, target)
    clients = read(source, password)
    if expected is not None and not same_content(clients, expected):
        raise ValueError(INVALID)
    if expected_fingerprint is not None and fingerprint(clients) != expected_fingerprint:
        raise ValueError(INVALID)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".nutricore-partial-") as folder:
        temp = Path(folder) / "clients.sqlite3"
        temp.touch(exist_ok=False)
        with schema.connection(temp, writable=True) as db:
            schema.create_tables(db, clients.version)
            db.execute({1: "PRAGMA user_version=1", 2: "PRAGMA user_version=2",
                        3: "PRAGMA user_version=3"}[clients.version])
            for client in clients:
                owner = client.owner
                if clients.version == 1:
                    payload = schema.protect(schema.PREFIX + client.cases[0].model_dump_json().encode())
                    db.execute("INSERT INTO records(id,payload) VALUES(?,?)", (owner, payload))
                    continue
                db.execute("INSERT INTO clients(id) VALUES(?)", (owner,))
                history = zip(client.tokens, client.cases, strict=True)
                for i, (token, case) in enumerate(history, 1):
                    prefix = schema.revision_prefix(owner, token, i)
                    payload = schema.protect(prefix + case.model_dump_json().encode())
                    db.execute("INSERT INTO case_revisions(id,client_id,revision,payload) "
                               "VALUES(?,?,?,?)", (token, owner, i, payload))
                for row in client.records:
                    insert(db, owner, row)
        if not same_content(snapshot(temp), clients):
            raise ValueError(INVALID)
        checked_paths(source, target)
        publish(temp, target)
    return counts(clients)
