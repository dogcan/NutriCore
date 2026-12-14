"""Immutable local snapshots, isolated from the Menu 28 recipe tables."""
import json
from dataclasses import asdict
from decimal import Decimal as D
from app.engine.batch import Card, Line


def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS batch_cards(
        id INTEGER PRIMARY KEY, parent INTEGER REFERENCES batch_cards(id),
        revision INTEGER NOT NULL, name TEXT NOT NULL, kind TEXT NOT NULL,
        source TEXT NOT NULL, portion TEXT, items TEXT NOT NULL,
        created_utc TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(parent))""")


def save(db, card, parent=None):
    revision = 1
    if parent is not None:
        row = db.execute("SELECT revision FROM batch_cards WHERE id=?", (parent,)).fetchone()
        if not row or db.execute("SELECT 1 FROM batch_cards WHERE parent=?", (parent,)).fetchone():
            raise ValueError("Güncel sürümü aç veya yeni kopya kaydet.")
        revision = row[0] + 1
    payload = json.dumps([asdict(x) for x in card.lines], default=str, ensure_ascii=False)
    return db.execute("""INSERT INTO batch_cards(parent,revision,name,kind,source,portion,items)
        VALUES(?,?,?,?,?,?,?)""", (parent, revision, card.name, card.kind, card.source,
        str(card.portion) if card.portion else None, payload)).lastrowid


def load(db, key):
    row = db.execute("SELECT name,kind,source,portion,items FROM batch_cards WHERE id=?", (key,)).fetchone()
    if not row:
        raise ValueError("Kayıt yok.")
    lines = tuple(Line(x["name"], D(x["net"]), x["unit"],
                       None if x["waste"] is None else D(x["waste"])) for x in json.loads(row[4]))
    return Card(*row[:3], lines, D(row[3]) if row[3] else None)
