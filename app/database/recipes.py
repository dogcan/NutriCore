"""Recipes use net ingredient weights and an independent final yield, in grams."""
from dataclasses import dataclass, replace
from decimal import Decimal as D
from app.database.filters import number
from app.database.portions import food


@dataclass(frozen=True)
class Recipe:
    name: str
    items: tuple
    final: D
    servings: int
    id: int | None = None
    revision: int = 0

    @property
    def raw(self):
        return sum(g for _,g in self.items)

    def copy(self,name):
        return replace(self,name=name,id=None,revision=0)

    def validate(self):
        if not self.name.strip() or not self.name.isprintable() or len(self.name)>100:
            raise ValueError("1–100 karakterlik tarif adı gir.")
        if not self.items or any(not number(g) for _,g in self.items):
            raise ValueError("En az bir malzeme ve pozitif net gram gerekli.")
        if not number(self.final) or self.final>self.raw:
            raise ValueError("Son ağırlık pozitif olmalı ve girdileri aşmamalı. Eklenen suyu da kaydet.")
        if type(self.servings) is not int or not 1<=self.servings<=10000:
            raise ValueError("Porsiyon sayısı 1–10000 arasında tam sayı olmalı.")


def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS recipes(
        id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_key TEXT UNIQUE NOT NULL,
        final_g TEXT NOT NULL, servings INTEGER NOT NULL CHECK(servings>0),
        revision INTEGER NOT NULL DEFAULT 1)""")
    db.execute("""CREATE TABLE IF NOT EXISTS recipe_items(
        recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
        pos INTEGER NOT NULL, food_id INTEGER NOT NULL REFERENCES foods(id),
        net_g TEXT NOT NULL, PRIMARY KEY(recipe_id,pos))""")


def save(db,r):
    r.validate()
    data=(r.name.strip(),r.name.strip().casefold(),str(r.final),r.servings)
    db.execute("SAVEPOINT save_recipe")
    try:
        if r.id is None:
            key=db.execute("INSERT INTO recipes(name,name_key,final_g,servings) VALUES(?,?,?,?)",data).lastrowid
        else:
            key=r.id
            cur=db.execute("""UPDATE recipes SET name=?,name_key=?,final_g=?,servings=?,
                revision=revision+1 WHERE id=? AND revision=?""",(*data,key,r.revision))
            if cur.rowcount!=1:
                raise ValueError("Tarif değişmiş. Yeniden aç.")
            db.execute("DELETE FROM recipe_items WHERE recipe_id=?",(key,))
        db.executemany("INSERT INTO recipe_items VALUES(?,?,?,?)",
                       ((key,i,f,str(g)) for i,(f,g) in enumerate(r.items,1)))
    except Exception:
        db.execute("ROLLBACK TO save_recipe")
        raise
    finally:
        db.execute("RELEASE save_recipe")
    return key


def load(db,key):
    row=db.execute("SELECT name,final_g,servings,revision FROM recipes WHERE id=?",(key,)).fetchone()
    if not row:
        raise ValueError("Tarif bulunamadı.")
    items=tuple((f,D(g)) for f,g in db.execute("SELECT food_id,net_g FROM recipe_items WHERE recipe_id=? ORDER BY pos",(key,)))
    return Recipe(row[0],items,D(row[1]),row[2],key,row[3])


def soup(db):
    amounts=[("172420",200),("170000",100),("170393",80),("171413",20),("173468",5),("174158",1500)]
    return Recipe("Mercimek çorbası (ders)",tuple((food(db,k)[0],D(g)) for k,g in amounts),D(1650),6)


def analysis(db,r):
    r.validate()
    keys=list(db.execute("SELECT code,name,unit FROM nutrients ORDER BY rowid"))
    sums={k:D(0) for k,_,_ in keys}
    gaps={k:[] for k,_,_ in keys}
    for pos,(fid,g) in enumerate(r.items,1):
        if not db.execute("SELECT 1 FROM foods WHERE id=?",(fid,)).fetchone():
            raise ValueError("Kayıtlı malzeme bulunamadı.")
        values=dict(db.execute("SELECT nutrient_code,amount FROM food_nutrients WHERE food_id=?",(fid,)))
        for code in sums:
            if values.get(code) is None:
                gaps[code].append(pos)
            else:
                sums[code]+=D(str(values[code]))*g/100
    for code,name,unit in keys:
        total=sums[code]
        if code=="water" and r.final!=r.raw:
            yield code,name,unit,None,gaps[code]
            continue
        vals=None if gaps[code] else (total,total*100/r.final,total/r.servings)
        yield code,name,unit,vals,gaps[code]
