"""S11. Bounded SR Legacy exercise with three additional teaching recipes."""
from dataclasses import replace
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory

from app.database import catalog, portions, recipes
from app.database.meal import origin
from app.services.menu_builder import Dish, Food, Pattern, build_slots
from app.services.menu_daily import simulate_day
from prototypes.catalog_menu import LABELS, patterns, prepare
from prototypes.daily_menu import DAY, example


NAMES = {**LABELS, "168878": "Pişmiş uzun taneli pirinç", "170440": "Haşlanmış patates",
         "169097": "Portakal"}
INGREDIENTS = ("169230", "167747", "170416", "175203", "172421")
WIDE_NAMES = {"169704": "Pişmiş esmer pirinç", "170285": "Pişmiş arpa",
              "171496": "Fırında hindi göğsü", "175168": "Pişmiş Atlantik somonu",
              "169118": "Armut", "169928": "Sarı şeftali"}


def add_recipes(db):
    def save(name, ingredients):
        items = tuple((portions.food(db, code)[0], D(grams)) for code, grams in ingredients)
        return recipes.save(db, recipes.Recipe(name, items, sum(g for _, g in items), 1))

    cacik = save("Cacık", (("171284", 100), ("168409", 50), ("169230", 2), ("174158", 48)))
    dressing = (("170000", 25), ("167747", 10), ("170416", 5), ("171413", 10), ("170457", 30))
    piyaz = save("Fasulye piyazı", (("175203", 120), *dressing))
    salad = save("Mercimek salatası", (("172421", 120), *dressing))
    return cacik, piyaz, salad


def expanded(root, *, wide=False):
    soup, allowed = prepare(root)
    with catalog.catalog(root) as db:
        cacik, piyaz, salad = add_recipes(db)
        allowed = allowed.union(origin(db, portions.food(db, code)[0])
                                for code in (*NAMES, *INGREDIENTS))
        if wide:
            allowed = allowed.union(origin(db, portions.food(db, code)[0]) for code in WIDE_NAMES)
    servings = (D(1), D("1.5"))
    mains = (D(75), D(85), D(100))
    fruit = (D(150), D(200))
    schedule = (
        patterns(soup)[0],
        Pattern("Öğle", "12:30", (
            (Dish(soup, 1, servings),),
            (Food("168878", (D(250), D(270))), Food("170440", (D(300),))),
            (Dish(cacik, 1, servings),),
        )),
        Pattern("Akşam", "19:00", (
            (Food("171477", mains), Food("173718", mains)),
            (Dish(piyaz, 1, servings), Dish(salad, 1, servings)),
            (Food("171688", fruit), Food("169097", fruit)),
        )),
    )
    if wide:
        morning, lunch, dinner = schedule
        soup_group, starch, side = lunch.components
        meat, salads, fruits = dinner.components
        starch += (Food("169704", (D(200), D(250), D(300))), Food("170285", (D(200), D(250))))
        meat += (Food("171496", mains), Food("175168", mains))
        fruits += (Food("169118", fruit), Food("169928", fruit))
        schedule = (morning, replace(lunch, components=(soup_group, starch, side)),
                    replace(dinner, components=(meat, salads, fruits)))
    base, exercise = example()
    request = replace(base, slots=build_slots(schedule, root=root, wide=wide), allowed=allowed,
                      catalog_version="SR Legacy 2018-04", rules_version="exercise-v4", wide=wide)
    return request, replace(exercise, source="Kurgusal katalog denemesi " + ("S12" if wide else "S11"))


def main():
    with TemporaryDirectory() as folder:
        request, exercise = expanded(Path(folder))
    print("Kurgusal eğitim denemesi · USDA SR Legacy 2018-04 · Beslenme önerisi değildir.")
    print("Tariflerde pişirme kaybı uygulanmadı. Dış tuz katkısı toplama dahildir.")
    macros = ("protein", "carb_total", "fat")
    for required in (macros, (*macros, "energy")):
        result = simulate_day(request, exercise, day=DAY, required=required)
        menu = result.sodium.menu
        print("\nSodyum ve üç makro bağlayıcı · Enerji",
              "tam eşitlik" if "energy" in required else "sıralama hedefi")
        print(f"{menu.checked} birleşim · {menu.incomplete} eksik · {menu.violations} elenen · "
              f"{len(menu.candidates)} gösterilen / {menu.distinct} farklı içerik")
        for candidate, rows, mg in zip(menu.candidates, result.comparisons,
                                       result.sodium.totals_mg, strict=True):
            for entry in candidate.entries:
                labels = [f"{NAMES.get(r.item.fdc, r.item.label.split(' • ')[0])} {r.grams:f} g"
                          for r in entry.lines]
                print(entry.name, "·", ", ".join(labels))
            print(" · ".join(f"{r.nutrient.name} {r.nutrient.value.complete_amount:.2f} {r.target.unit}"
                             for r in rows), f"· Sodyum {D(mg.numerator)/mg.denominator:.2f} mg")


if __name__ == "__main__":
    main()
