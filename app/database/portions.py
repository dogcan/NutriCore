"""USDA grams apply to one entire displayed row, including its stated quantity."""
import hashlib
import io
from decimal import Decimal as D
from app.engine.nutrient_totals import contribution
from zipfile import ZipFile
from app.database.usda import ARCHIVE, HASH, SOURCE, rows, verified
from app.database.catalog import catalog, check
from app.database.filters import number

LOCAL=("NutriCore yerel ölçüm","1")
UNITS={"cup":"ABD cup", "oz":"ons", "fl oz":"sıvı ons", "tbsp":"ABD yemek kaşığı",
       "tablespoon":"ABD yemek kaşığı", "tsp":"ABD çay kaşığı", "piece":"parça",
       "large":"büyük", "medium":"orta", "small":"küçük", "extra large":"çok büyük",
       "extra small":"çok küçük", "slice":"dilim", "almond":"badem", "serving":"porsiyon",
       "fillet":"fileto", "lb":"libre", "container":"kap", "jar":"kavanoz"}


def describe(raw):
    for key in sorted(UNITS,key=len,reverse=True):
        if raw==key or raw.startswith((key+" ",key+",")):
            return f"{UNITS[key]} ({raw})"
    return raw


def ingest(root=None,archive=ARCHIVE):
    data=archive.read_bytes()
    if hashlib.sha256(data).hexdigest()!=HASH:
        raise ValueError("USDA arşiv özeti uyuşmuyor.")
    with ZipFile(io.BytesIO(data)) as z, catalog(root) as db:
        db.execute("BEGIN IMMEDIATE")
        src=db.execute("SELECT id FROM sources WHERE provider=? AND release=?",SOURCE).fetchone()
        if not src:
            raise ValueError("Önce 23 → 1 ile USDA besinlerini aktar.")
        sid=src[0]
        verified(db,sid)
        ids=dict(db.execute("SELECT external_id,id FROM foods WHERE source_id=?",(sid,)))
        pending=[]
        skipped=0
        for row in rows(z,"food_portion"):
            n=number(row["amount"])
            grams=number(row["gram_weight"])
            label=row["modifier"].strip()
            if not n or not grams or not label:
                skipped+=1
                continue
            key=ids[row["fdc_id"]]
            text=f"{n:f} {describe(label)} [USDA {row['id']}]"
            pending.append((key,text,float(grams),sid))
        if (len(pending),len({r[0] for r in pending}),skipped)!=(14431,7526,18):
            raise ValueError("Beklenmeyen porsiyon kayıtları.")
        start=db.total_changes
        db.executemany("""INSERT INTO portions(food_id,label,grams,source_id) VALUES(?,?,?,?)
                        ON CONFLICT(food_id,label) DO NOTHING""",pending)
        added=db.total_changes-start
        actual=set(db.execute("SELECT food_id,label,grams,source_id FROM portions WHERE source_id=?",(sid,)))
        if not actual.issuperset(pending):
            raise ValueError("Porsiyon verileri uyuşmuyor. Değişiklikler geri alındı.")
        check(db)
        return added


def food(db,fdc):
    result=db.execute("""SELECT f.id,f.name FROM foods f JOIN sources s ON s.id=f.source_id
        WHERE s.provider=? AND s.release=? AND f.external_id=?""",(*SOURCE,fdc)).fetchone()
    if not result:
        raise ValueError("FDC kimliği bulunamadı. Menü 23 veya 24 ile ara.")
    return result


def add_local(db,fid,label,grams):
    label=label.strip()
    g=number(grams)
    if not label or len(label)>80 or not label.isprintable() or not g:
        raise ValueError("1–80 karakterlik ad ve pozitif net gram gerekli.")
    db.execute("""INSERT INTO sources(provider,release,license) VALUES(?,?,'Yerel kullanıcı')
                ON CONFLICT(provider,release) DO NOTHING""",LOCAL)
    sid=db.execute("SELECT id FROM sources WHERE provider=? AND release=?",LOCAL).fetchone()[0]
    cur=db.execute("""INSERT INTO portions(food_id,label,grams,source_id) VALUES(?,?,?,?)
                    ON CONFLICT(food_id,label) DO NOTHING""",(fid,"Kişisel • "+label,float(g),sid))
    if not cur.rowcount:
        raise ValueError("Aynı isim mevcut. Farklı ad kullan.")


def measures(db,fid):
    return db.execute("SELECT label,grams FROM portions WHERE food_id=? ORDER BY rowid",(fid,)).fetchall()


def edible(gross,waste):
    g,w=number(gross),number(waste)
    if not g or w>=g:
        raise ValueError("Fire, brüt ağırlıktan küçük olmalı.")
    return g-w


def multiply(grams,raw):
    aliases={"1/4":"0.25","1/2":"0.5","3/4":"0.75","¼":"0.25","½":"0.5","¾":"0.75"}
    total=number(grams)*number(aliases.get(raw,raw))
    if not 0<total<=100000:
        raise ValueError("Toplam 0–100000 g aralığında olmalı. Sıfır kabul edilmez.")
    return total


def nutrients(db,fid,grams):
    g=D(str(grams))
    for name,unit,n in db.execute("""SELECT n.name,n.unit,v.amount FROM nutrients n
        LEFT JOIN food_nutrients v ON n.code=v.nutrient_code AND v.food_id=? ORDER BY n.rowid""",(fid,)):
        yield name,unit,contribution(n, g)
