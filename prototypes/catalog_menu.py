"""Offline SR Legacy teaching demo. Always create an isolated temporary catalog."""
from dataclasses import replace
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory

from app.database import catalog, portions, recipes, usda
from app.database.meal import origin
from app.services.menu_builder import Dish, Food, Pattern, build_slots
from app.services.menu_daily import simulate_day
from prototypes.daily_menu import DAY, example


LABELS = {
    "173424": "Haşlanmış yumurta", "172688": "Tam buğday ekmeği",
    "170457": "Çiğ domates", "168409": "Kabuklu salatalık",
    "171284": "Tam yağlı sade yoğurt", "170287": "Pişmiş bulgur",
    "173757": "Tuzsuz haşlanmış nohut", "171477": "Fırında derisiz tavuk göğsü",
    "173718": "Pişmiş gökkuşağı alabalığı", "171688": "Kabuklu elma",
    "170187": "Ceviz içi", "171413": "Zeytinyağı",
}
SOUP = ("172420", "170000", "170393", "171413", "173468", "174158")


def prepare(root):
    if (root / "foods.sqlite3").exists():
        raise ValueError("Deneme için boş bir geçici dizin gerekli.")
    usda.import_usda(root)
    portions.ingest(root)
    with catalog.catalog(root) as db:
        recipes.setup(db)
        recipe_id = recipes.save(db, recipes.soup(db))
        allowed = frozenset(origin(db, portions.food(db, fdc)[0]) for fdc in (*LABELS, *SOUP))
    return recipe_id, allowed


def patterns(recipe_id):
    return (
        Pattern("Kahvaltı", "08:00", (
            (Food("173424", (D(1), D(2)), "1 büyük (large) [USDA 92500]"),),
            (Food("172688", (D(1), D(2)), "1 dilim (slice) [USDA 91108]"),),
            (Food("170457", (D(100),)), Food("168409", (D(100),))),
            (Food("170187", (D(20), D(30))),),
        )),
        Pattern("Öğle", "12:30", (
            (Dish(recipe_id, 1, (D(1), D("1.5"))),),
            (Food("170287", (D(150), D(200))),),
            (Food("171284", (D(150), D(200))),),
        )),
        Pattern("Akşam", "19:00", (
            (Food("173757", (D(150), D(200))), Food("171477", (D(150), D(200))),
             Food("173718", (D(150), D(200)))),
            (Food("170287", (D(150), D(200))),),
            (Food("171688", (D(150),)),),
            (Food("171413", (D(10), D(15))),),
        )),
    )


def generate(root, recipe_id, allowed):
    base, exercise = example()
    slots = build_slots(patterns(recipe_id), root=root)
    request = replace(base, slots=slots, allowed=allowed, catalog_version="SR Legacy 2018-04",
                      rules_version="exercise-v3")
    return simulate_day(request, replace(exercise, source="Kurgusal katalog denemesi S10"), day=DAY)


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        result = generate(root, *prepare(root))
    menu = result.sodium.menu
    print("USDA SR Legacy 2018-04 · Kurgusal eğitim denemesi · Beslenme önerisi değildir.")
    print("Mercimek çorbası için pişirme kaybı uygulanmadı. Dış tuz katkısı toplama dahildir.")
    print("Yalnız sodyum sınırı bağlayıcıdır. Diğer hedefler sıralama içindir.")
    print(f"{menu.checked} birleşim · {menu.incomplete} eksik · {menu.violations} sınır ihlali · "
          f"{menu.distinct} farklı içerik")
    for idx, (candidate, rows, mg) in enumerate(zip(menu.candidates, result.comparisons,
                                                   result.sodium.totals_mg, strict=True), 1):
        print(f"\nAlternatif {idx}")
        for entry in candidate.entries:
            print(entry.at, entry.name)
            for line in entry.lines:
                label = LABELS.get(line.item.fdc, line.item.label)
                measure = f" · {line.quantity} porsiyon" if line.unit == "porsiyon" else ""
                print(f"  {label} · {line.grams:f} g{measure}")
        for row in rows:
            t = row.target
            goal = str(t.low) if t.low == t.high else f"{t.low}–{t.high}"
            print(f"{row.nutrient.name} {row.nutrient.value.complete_amount:.2f} {t.unit}"
                  f" · Hedef {goal} {t.unit} · {row.status}")
        print(f"Sodyum {D(mg.numerator) / mg.denominator:.2f} mg")


if __name__ == "__main__":
    main()
