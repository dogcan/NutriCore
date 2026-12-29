"""Offline catalog. Only the separate SQL practice file receives synthetic records."""
import os
from pathlib import Path
import sqlite3
from app.engine.nutrient_totals import contribution, total
from contextlib import closing, contextmanager

ROOT = Path(os.environ.get("LOCALAPPDATA") or Path.home()/".local"/"share") / "NutriCore"
SCHEMA = Path(__file__).with_name("schema.sql")
IDS = {False: 0x4E434154, True: 0x4E44454D}


def seed(db):
    db.execute("INSERT INTO sources VALUES(1,'NutriCore SQL ders verisi','1','SENTETİK',NULL)")
    for i,(name,state,protein,na) in enumerate([
        ("Örnek A","çiğ",20,0),("Örnek A","pişmiş",25,None),("Örnek B","çiğ",8,120)
    ],1):
        key = f"D{i}"
        db.execute("INSERT INTO foods VALUES(?,1,?,?,?)",(i,key,name,state))
        db.execute("INSERT INTO aliases VALUES(?,?,?,0)",(i,"tr",name))
        db.execute("INSERT INTO portions VALUES(?,?,?,1)",(i,"Ders porsiyonu",150))
        for code,value in [("protein",protein),("na",na)]:
            db.execute("INSERT INTO food_nutrients VALUES(?,?,?,?,1,?)",
                       (i,code,value,"unknown" if value is None else "estimated",key))


@contextmanager
def catalog(root=None, demo=False):
    folder = ROOT if root is None else Path(root)
    folder.mkdir(parents=True,exist_ok=True)
    path = folder / ("practice.sqlite3" if demo else "foods.sqlite3")
    with closing(sqlite3.connect(path,timeout=4)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        identity = db.execute("PRAGMA application_id").fetchone()[0]
        if version==0 and identity==0 and not db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
            with db:
                db.executescript("BEGIN IMMEDIATE;\n"+SCHEMA.read_text(encoding="utf-8"))
                if demo:
                    seed(db)
                db.execute(f"PRAGMA application_id={IDS[demo]}")
                db.execute("PRAGMA user_version=1")
        elif version not in ((1,) if demo else (1, 2)) or identity!=IDS[demo]:
            raise ValueError("Dosya türü veya şema sürümü uyuşmuyor. Dosya değiştirilmedi.")
        if version == 2:
            from app.database.migrations import verify_schema
            verify_schema(db)
        with db:
            yield db


def check(db):
    if db.execute("PRAGMA quick_check").fetchone()!=("ok",) or db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Veri bütünlüğü kontrolü başarısız.")
    return tuple(db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                 for table in ("foods","nutrients","food_nutrients"))


def totals(db,items,code):
    from decimal import Decimal, InvalidOperation
    contributions = []
    foods = []
    if not items:
        raise ValueError("Besin seçilmedi.")
    for food, grams in items:
        try:
            g = Decimal(str(grams))
        except InvalidOperation:
            raise ValueError("Gramı kontrol et.") from None
        if not g.is_finite() or not 0<g<=100000:
            raise ValueError("Gramı kontrol et.")
        row=db.execute("SELECT per_100g FROM composition WHERE food_id=? AND code=?",(food,code)).fetchone()
        if not row:
            raise ValueError("Besin veya besin ögesi bulunamadı.")
        foods.append(food)
        contributions.append(contribution(row[0], g))
    result = total(contributions)
    return result.complete_amount, [foods[pos - 1] for pos in result.gaps]


@contextmanager
def read_catalog(root=None):
    """Open an existing food catalog without initializing or upgrading it."""
    path = (ROOT if root is None else Path(root)) / "foods.sqlite3"
    if not path.is_file():
        raise ValueError("Önce Menü 23 ile USDA verilerini aktar.")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("PRAGMA application_id").fetchone() != (IDS[False],)
                or db.execute("PRAGMA user_version").fetchone()[0] not in (1, 2)):
            raise ValueError("Katalog türü veya sürümü desteklenmiyor.")
        if db.execute("PRAGMA user_version").fetchone() == (2,):
            from app.database.migrations import verify_schema
            verify_schema(db)
        yield db
