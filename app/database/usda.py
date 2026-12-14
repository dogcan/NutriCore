"""USDA FoodData Central, SR Legacy April 2018. Read the pinned CSV archive in place."""
import csv
import hashlib
import io
import math
from pathlib import Path
from zipfile import ZipFile
from app.database.catalog import catalog,check

ARCHIVE = Path(__file__).resolve().parents[2]/"data"/"sr2018.zip"
BASE = "FoodData_Central_sr_legacy_food_csv_2018-04"
URL = f"https://fdc.nal.usda.gov/fdc-datasets/{BASE}.zip"
HASH = "b80817294b8850530aaedf2e515c02593b1824f763a0ff356e5c2081643e6fd0"
SOURCE = ("USDA FoodData Central - SR Legacy","2018-04")
COUNTS = (7793,99136)
CODES = dict(zip("1003 1004 1005 1008 1051 1079 1087 1089 1090 1091 1092 1093 1095".split(),
                 "protein fat carb_total energy water fiber ca fe mg p k na zn".split(),strict=True))


def rows(z,table):
    with z.open(f"{BASE}/{table}.csv") as raw, io.TextIOWrapper(raw,encoding="utf-8-sig",newline="") as f:
        yield from csv.DictReader(f,strict=True)


def counts(db,sid):
    return (db.execute("SELECT COUNT(*) FROM foods WHERE source_id=?",(sid,)).fetchone()[0],
            db.execute("SELECT COUNT(*) FROM food_nutrients WHERE source_id=? AND nutrient_code IN (" + ",".join("?" for _ in CODES) + ")",(sid,*CODES.values())).fetchone()[0])


def verified(db,sid):
    check(db)
    if counts(db,sid)!=COUNTS:
        raise ValueError("USDA kayıt sayısı uyuşmuyor. Mevcut veriler korunuyor.")


def load(db,z,sid):
    units={r["id"]:r["unit_name"].lower() for r in rows(z,"nutrient")}
    local=dict(db.execute("SELECT code,lower(unit) FROM nutrients"))
    for key,code in CODES.items():
        if key not in units or units[key]!=local.get(code):
            raise ValueError(f"Birim uyuşmazlığı • {code}")
    ids={}
    for r in rows(z,"food"):
        key=r["fdc_id"]
        if not key.isdigit() or r["data_type"]!="sr_legacy_food":
            raise ValueError("Geçersiz USDA kaydı.")
        ids[key]=db.execute("INSERT INTO foods(source_id,external_id,name,preparation) VALUES(?,?,?,?)",
                            (sid,key,r["description"].strip(),"USDA açıklamasına bak")).lastrowid

    def values():
        for r in rows(z,"food_nutrient"):
            code=CODES.get(r["nutrient_id"])
            if code is None:
                continue
            amount=float(r["amount"])
            if not math.isfinite(amount) or amount<0:
                raise ValueError("Geçersiz değer.")
            yield ids[r["fdc_id"]],code,amount,"reported",sid,r["id"]
    db.executemany("INSERT INTO food_nutrients(food_id,nutrient_code,amount,quality,source_id,source_record) VALUES(?,?,?,?,?,?)",values())


def import_usda(root=None,archive=ARCHIVE):
    data=Path(archive).read_bytes()
    if hashlib.sha256(data).hexdigest()!=HASH:
        raise ValueError("Arşiv SHA-256 kontrolünden geçmedi. Güncellemedeki data/sr2018.zip dosyasını geri yükle.")
    with ZipFile(io.BytesIO(data)) as z, catalog(root) as db:
        db.execute("BEGIN IMMEDIATE")
        current=db.execute("SELECT id FROM sources WHERE provider=? AND release=?",SOURCE).fetchone()
        if current:
            verified(db,current[0])
            return False
        sid=db.execute("INSERT INTO sources(provider,release,license,url) VALUES(?,?,?,?)",
                       (*SOURCE,"CC0 1.0",URL)).lastrowid
        load(db,z,sid)
        verified(db,sid)
    return True


def search(db,term):
    return db.execute("""SELECT f.external_id,f.name,
        MAX(CASE WHEN n.nutrient_code='energy' THEN n.amount END),
        MAX(CASE WHEN n.nutrient_code='protein' THEN n.amount END)
        FROM foods f JOIN sources s ON s.id=f.source_id
        LEFT JOIN food_nutrients n ON n.food_id=f.id
        WHERE s.provider=? AND s.release=? AND
        (instr(lower(f.name),lower(?))>0 OR f.external_id=?)
        GROUP BY f.id ORDER BY f.name,f.external_id LIMIT 20""",(*SOURCE,term,term)).fetchall()
