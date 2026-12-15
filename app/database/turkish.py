"""Versioned SR Legacy Turkish search suggestions. Never replace source names."""
import csv
import re
import unicodedata
from pathlib import Path
from app.database.usda import SOURCE

FILE=Path(__file__).with_name("tr_sr.csv")
GROUPS={"s":"Sade et","h":"Hazır/işlenmiş","m":"Markalı","g":"Diğer"}
ORDER="sghm"


def fold(text):
    text=unicodedata.normalize("NFD",text.casefold().replace("ı","i"))
    return " ".join(re.findall(r"[a-z0-9]+","".join(x for x in text if not unicodedata.combining(x))))


def words(text):
    stems={"gogsu":"gogus","gogus":"gogus","gogs":"gogus","ekmegi":"ekmek",
           "pismis":"pismis","haslanmis":"haslanmis","firinlanmis":"firin","paneli":"pane"}
    return {stems.get(x,x) for x in fold(text).split()}


def records_for_search(db):
    src=db.execute("SELECT id FROM sources WHERE provider=? AND release=?",SOURCE).fetchone()
    if not src:
        raise ValueError("Önce 23 → 1 ile USDA verilerini aktar.")
    with FILE.open(encoding="utf-8-sig",newline="") as f:
        records=list(csv.DictReader(f))
    seen=set()
    for r in records:
        key=r["fdc"]
        food=db.execute("SELECT id,name FROM foods WHERE source_id=? AND external_id=?",(src[0],key)).fetchone()
        if not food or food[1]!=r["original"] or key in seen or r["group"] not in GROUPS or not r["label"].strip():
            raise ValueError(f"USDA eşleşmesi doğrulanamadı • {key}")
        seen.add(key)
        r["id"]=food[0]
    if len(records)!=171:
        raise ValueError("Türkçe dosya eksik.")
    flags=set(db.execute("SELECT food_id,alias FROM aliases WHERE language='tr' AND verified=1"))
    for r in records:
        r["verified"]=(r["id"],r["label"]) in flags
    return records


def install(db):
    records = records_for_search(db)
    pending = [(r["id"], name) for r in records for name in (r["label"], r["synonyms"]) if name]
    db.executemany("""INSERT INTO aliases(food_id,language,alias,verified) VALUES(?,'tr',?,0)
                      ON CONFLICT(food_id,language,alias) DO NOTHING""",pending)
    return records


def find(records,query,group=""):
    required=words(query)
    if not required:
        raise ValueError("Arama için bir kelime gir.")
    if group and group not in GROUPS:
        raise ValueError("Grup geçersiz.")
    hits=[]
    for r in records:
        tokens=words(r["label"]+" "+r["synonyms"])
        if group and r["group"]!=group:
            continue
        if query==r["fdc"] or all(any(x.startswith(t) for x in tokens) for t in required):
            hits.append(r)
    return sorted(hits,key=lambda r:(ORDER.index(r["group"]),fold(r["label"]),r["fdc"]))
