"""Optional extension of an existing SR Legacy catalog. Never overwrite base records."""
import csv
import hashlib
import io
import math
from pathlib import Path
from zipfile import ZipFile
from app.database.catalog import catalog, check
from app.database.usda import ARCHIVE, HASH, SOURCE, rows, verified

UNITS={"G":"g","MG":"mg","UG":"µg"}
FILE=Path(__file__).with_name("extended.csv")


def definitions(z):
    with FILE.open(encoding="utf-8-sig",newline="") as f:
        entries=list(csv.DictReader(f))
    meta={r["id"]:r for r in rows(z,"nutrient")}
    if len({e["code"] for e in entries})!=67 or len({e["id"] for e in entries})!=len(entries):
        raise ValueError("Tanım listesi eksik veya tekrarlı.")
    for e in entries:
        item=meta[e["id"]]
        if e["unit"]!=item["unit_name"] or e["original"]!=item["name"]:
            raise ValueError("USDA besin ögesi adı veya birimi uyuşmuyor.")
    return entries


def insert_values(db,z,sid,entries):
    ids=dict(db.execute("SELECT external_id,id FROM foods WHERE source_id=?",(sid,)))
    codes={e["id"]:e["code"] for e in entries}
    def records():
        for r in rows(z,"food_nutrient"):
            code=codes.get(r["nutrient_id"])
            if not code:
                continue
            n=float(r["amount"])
            if not math.isfinite(n) or n<0:
                raise ValueError("Geçersiz USDA değeri.")
            yield ids[r["fdc_id"]],code,n,"reported",sid,r["id"]
    db.executemany("INSERT INTO food_nutrients(food_id,nutrient_code,amount,quality,source_id,source_record) VALUES(?,?,?,?,?,?)",records())


def extend(root=None,archive=ARCHIVE):
    data=Path(archive).read_bytes()
    if hashlib.sha256(data).hexdigest()!=HASH:
        raise ValueError("USDA arşivinin SHA-256 doğrulaması başarısız.")
    with ZipFile(io.BytesIO(data)) as z, catalog(root) as db:
        entries=definitions(z)
        expected={e["code"]:int(e["count"]) for e in entries}
        db.execute("BEGIN IMMEDIATE")
        source=db.execute("SELECT id FROM sources WHERE provider=? AND release=?",SOURCE).fetchone()
        if not source:
            raise ValueError("Önce menü 23 → 1 ile temel verileri aktar.")
        sid=source[0]
        verified(db,sid)
        def current():
            return {code:n for code,n in db.execute("""SELECT nutrient_code,count(amount)
                FROM food_nutrients WHERE source_id=? GROUP BY nutrient_code""",(sid,)) if code in expected}
        known={k:(name,u) for k,name,u in db.execute("SELECT code,name,unit FROM nutrients")}
        for e in entries:
            k=e["code"]
            pair=(e["label"],UNITS[e["unit"]])
            if k in known and known[k]!=pair:
                raise ValueError(f"Mevcut tanımla çakışma • {k}")
            if k not in known:
                db.execute("INSERT INTO nutrients VALUES(?,?,?)",(k,*pair))
        before=current()
        if not before:
            insert_values(db,z,sid,entries)
        if current()!=expected:
            raise ValueError("Eksik veya çakışan genişletilmiş kayıtlar. Değişiklikler geri alındı.")
        check(db)
        return not before
