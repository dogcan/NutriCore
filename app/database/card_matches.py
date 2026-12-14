"""Version-specific ingredient choices. Never infer edible unit weights."""
from dataclasses import dataclass
from decimal import Decimal as D
from app.database.batch_cards import load, setup as setup_cards
from app.database.filters import number
from app.database.portions import food
from app.database.recipes import Recipe
from app.database.turkish import fold
from app.database.usda import SOURCE

# Candidate order is for display only. No automatic selection.
OILS = "171413 171025 172336"
CANDIDATES = {
    "mercimek": "172420", "yesil mercimek": "172420",
    "un": "169761 168893", "yag": OILS+" 173430 173410", "sivi yag": OILS,
    "salca": "170459", "limon": "167746 167747", "tuz": "173468",
    "kemiksiz yagsiz dana eti": "171820 173121", "patates": "170026",
    "kuru sogan": "170000", "eriste": "169755 168927", "nane": "172239",
    "asurelik bugday": "168889", "nohut": "173756", "yogurt": "171284 170886",
    "kuru nane": "172239", "pirinc": "169756 168877", "sehriye": "168927",
    "bulgur": "170688", "karabiber": "170931", "pul biber": "170932",
    "makarna": "168927", "peynir": "173420", "brokoli": "170379",
    "sut": "172217 171265", "su": "174158",
}
LEVELS = ("yaklaşık", "yüksek", "düşük")


def candidates(name):
    return CANDIDATES.get(fold(name), "").split()


@dataclass(frozen=True)
class Match:
    fdc: str
    level: str
    each: D | None = None


def build(db, card, matches):
    if len(matches) != len(card.lines):
        raise ValueError("Eksik eşleştirme.")
    items = []
    for line, match in zip(card.lines, matches):
        if not isinstance(match, Match) or match.level not in LEVELS:
            raise ValueError("Eşleşme ve güven düzeyi gerekli.")
        fid, _ = food(db, match.fdc)
        if line.unit == "adet":
            if match.each is None or not number(match.each):
                raise ValueError("Bir tam adetten elde edilen yenilebilir gram gerekli.")
            grams = line.net * match.each
        else:
            if match.each is not None:
                raise ValueError("Gram satırına adet çarpanı uygulanamaz.")
            grams = line.net
        items.append((fid, grams))
    r = Recipe(card.name, tuple(items), sum(g for _,g in items), 1)
    r.validate()
    return r


def setup(db):
    setup_cards(db)
    db.execute("""CREATE TABLE IF NOT EXISTS card_profiles(
        id INTEGER PRIMARY KEY, card_id INTEGER NOT NULL REFERENCES batch_cards(id),
        label TEXT NOT NULL, provider TEXT NOT NULL, release TEXT NOT NULL,
        created_utc TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(card_id,label))""")
    db.execute("""CREATE TABLE IF NOT EXISTS card_matches(
        profile_id INTEGER NOT NULL REFERENCES card_profiles(id),
        pos INTEGER NOT NULL, food_id INTEGER NOT NULL REFERENCES foods(id),
        confidence TEXT NOT NULL, each_g TEXT, net_g TEXT NOT NULL,
        PRIMARY KEY(profile_id,pos))""")


def save_profile(db, key, label, matches):
    label = label.strip()
    if not label or len(label)>80 or not label.isprintable():
        raise ValueError("1–80 karakterlik profil adı gir.")
    recipe = build(db, load(db,key), matches)
    db.execute("SAVEPOINT match_write")
    try:
        pid = db.execute("INSERT INTO card_profiles(card_id,label,provider,release) VALUES(?,?,?,?)",
                         (key,label,*SOURCE)).lastrowid
        for pos, ((fid,g),m) in enumerate(zip(recipe.items,matches),1):
            db.execute("INSERT INTO card_matches VALUES(?,?,?,?,?,?)",
                       (pid,pos,fid,m.level,None if m.each is None else str(m.each),str(g)))
    except Exception:
        db.execute("ROLLBACK TO match_write")
        raise
    finally:
        db.execute("RELEASE match_write")
    return pid


def read_profile(db,key,pid):
    if not db.execute("""SELECT 1 FROM card_profiles WHERE id=? AND card_id=?
        AND provider=? AND release=?""",(pid,key,*SOURCE)).fetchone():
        raise ValueError("Profil bu karta veya veri sürümüne ait değil.")
    rows = db.execute("""SELECT m.pos,f.external_id,m.confidence,m.each_g,m.net_g
        FROM card_matches m JOIN foods f ON f.id=m.food_id JOIN sources s ON s.id=f.source_id
        WHERE m.profile_id=? AND s.provider=? AND s.release=? ORDER BY m.pos""",(pid,*SOURCE)).fetchall()
    matches = [Match(fdc,level,None if each is None else D(each)) for _,fdc,level,each,_ in rows]
    r = build(db,load(db,key),matches)
    if any(row[0]!=i or D(row[4])!=g for i,(row,(_,g)) in enumerate(zip(rows,r.items),1)):
        raise ValueError("Kart miktarları değişmiş.")
    return matches
