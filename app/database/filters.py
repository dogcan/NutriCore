"""Filter raw values per 100 g. Unknown values never satisfy an active bound."""
from decimal import Decimal as D
from app.database.usda import SOURCE
from app.database.turkish import words

RATIOS = {
    "leu_pro": ("Lösin mg/g protein","leu","protein",1000),
    "protein100": ("Protein g/100 kcal","protein","energy",100),
    "fiber100": ("Lif g/100 kcal","fiber","energy",100),
    "p_pro": ("Fosfor mg/g protein","p","protein",1),
    "na_pro": ("Sodyum mg/g protein","na","protein",1),
}


def number(raw):
    try:
        x=D(str(raw).replace(",","."))
    except ArithmeticError:
        raise ValueError("Geçerli bir sayı gir.") from None
    if not x.is_finite() or not 0<=x<=100000 or x.as_tuple().exponent < -6:
        raise ValueError("0–100000 aralığında, en fazla 6 ondalık basamak kullan.")
    return x


def density(row):
    out={}
    for code,(_,a,b,mult) in RATIOS.items():
        out[code]=row[a]*mult/row[b] if row.get(a) is not None and row.get(b) else None
    if all(row.get(k) is not None for k in ("ile","leu","val")):
        out["bcaa"]=row["ile"]+row["leu"]+row["val"]
    if row.get("epa") is not None and row.get("dha") is not None:
        out["epa_dha"]=row["epa"]+row["dha"]
    return out


def filters(text,allowed):
    limits={}
    for part in text.split(";"):
        if not part.strip():
            continue
        fields=part.lower().split()
        if len(fields)!=3 or fields[0] not in allowed or fields[0] in limits:
            raise ValueError("Her kodu bir kez kullan. Örnek protein 15 -; na - 150")
        key,a,b=fields
        low,high=[None if v=="-" else number(v) for v in (a,b)]
        if (low is None and high is None) or (low is not None and high is not None and low>high):
            raise ValueError("Alt ve üst sınırları kontrol et.")
        limits[key]=(low,high)
    return limits


def matches(row,limits):
    for key,(lo,hi) in limits.items():
        n=row.get(key)
        if n is None or (lo is not None and n<lo) or (hi is not None and n>hi):
            return False
    return True


def read_foods(db,records):
    tr={r["fdc"]:r for r in records}
    foods={}
    for key,name,code,n in db.execute("""SELECT f.external_id,f.name,v.nutrient_code,v.amount
         FROM foods f JOIN sources s ON s.id=f.source_id
         LEFT JOIN food_nutrients v ON v.food_id=f.id
         WHERE s.provider=? AND s.release=?""",SOURCE):
        if key not in foods:
            r=tr.get(key,{})
            foods[key]={"id":key,"original":name,"label":r.get("label",name),
                        "extra":r.get("synonyms",""),"tr":bool(r)}
        if code and n is not None:
            foods[key][code]=D(str(n))
    for row in foods.values():
        row.update(density(row))
    return foods


def search(foods,limits,sort,query="",only_tr=False):
    tokens=words(query)
    if query and not tokens:
        raise ValueError("Ad veya FDC kodu gir.")
    found=[]
    for row in foods.values():
        if only_tr and not row["tr"]:
            continue
        if not matches(row,limits):
            continue
        if tokens and query!=row["id"]:
            names=words(" ".join(row[k] for k in ("label","extra","original")))
            if not all(any(x.startswith(t) for x in names) for t in tokens):
                continue
        found.append(row)
    key=sort.lstrip("-")
    sign=-1 if sort.startswith("-") else 1
    return sorted(found,key=lambda r:(r.get(key) is None,sign*(r.get(key) or 0),r["id"]))


def compare(foods,ids,grams,keys):
    g=number(grams)
    if not g or not 2<=len(ids)<=3 or len(set(ids))!=len(ids) or any(i not in foods for i in ids):
        raise ValueError("2–3 farklı geçerli FDC kodu ve pozitif gram gir.")
    return {k:[None if foods[i].get(k) is None else
               foods[i][k] if k in RATIOS else foods[i][k]*g/100 for i in ids] for k in keys}


def sports_values(db, key, grams):
    g=number(grams)
    if not g:
        raise ValueError("Gram sıfır olamaz.")
    food=db.execute("""SELECT f.id,f.name FROM foods f JOIN sources s ON s.id=f.source_id
        WHERE s.provider=? AND s.release=? AND f.external_id=?""",(*SOURCE,key)).fetchone()
    if not food:
        raise ValueError("USDA kimliği bulunamadı.")
    row={k:D(str(n)) for k,n in db.execute("SELECT nutrient_code,amount FROM food_nutrients WHERE food_id=?",(food[0],)) if n is not None}
    row.update(density(row))
    for code, value in row.items():
        if code not in RATIOS and value is not None:
            row[code] = value * g / 100
    return food[1], g, row
