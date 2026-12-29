"""S13. Offline, fictional four-meal example. No user database access."""
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory

from app.database import catalog, portions, usda
from app.database.meal import origin
from app.engine.targets import Target
from app.services.menu_builder import Food, Pattern, build_slots
from app.services.menu_week import DayInput, simulate_week
from prototypes.turkish_menu import DAY, NAMES, WIDE_NAMES, expanded
from prototypes.wide_menu import SCENARIOS, run


SNACK = {"170872": "Az yağlı süt", "171284": "Yoğurt", "173944": "Muz",
         "173941": "Kuru kayısı", "173904": "Yulaf"}


def four_meals(root):
    request, exercise = expanded(root, wide=True)
    with catalog.read_catalog(root) as db:
        allowed = request.allowed.union(origin(db, portions.food(db, key)[0]) for key in SNACK)
    snack = Pattern("Ara öğün", "16:00", (
        (Food("170872", (D(300),)), Food("171284", (D(250),))),
        (Food("173944", (D(80),)), Food("173941", (D(30),))),
        (Food("173904", (D(60), D(45))),),
    ))
    dinner = Pattern("Akşam", "19:00", (
        tuple(Food(k, (D(120), D(140))) for k in ("171477", "171496", "173718", "175168")),
        (Food("168878", (D(225), D(250), D(275))),),
        (Food("171413", (D(15), D(25))),),
    ))
    slots = request.slots[:2] + build_slots((snack, dinner), root=root)
    targets = tuple(Target(t.code, t.unit, D(lo), D(hi)) for t, (lo, hi)
                    in zip(request.targets, SCENARIOS[-1], strict=True))
    return (replace(request, slots=slots, targets=targets, allowed=allowed, rules_version="exercise-v5"),
            replace(exercise, source="Kurgusal katalog denemesi S13"))


def schedule(request, exercise):
    # Rotate the available dairy/fruit pairs; keep both oat portions available.
    for offset, pair in enumerate((0, 3, 1, 2, 0, 3, 1)):
        day = DAY + timedelta(days=offset)
        snacks = request.slots[2][2*pair:2*pair+2]
        slots = (*request.slots[:2], snacks, request.slots[3])
        yield DayInput(day, replace(request, slots=slots), replace(exercise, day=day))


def main():
    with TemporaryDirectory() as folder:
        request, exercise = four_meals(Path(folder))
    print("S13 · Kurgusal eğitim denemesi · Beslenme önerisi değildir.")
    print("USDA FoodData Central · SR Legacy 2018-04 · CC0 1.0 ·", usda.URL)
    menu = run(request, exercise, SCENARIOS[-1]).sodium.menu
    print(f"{menu.checked} birleşim · {menu.checked-menu.violations-menu.incomplete} geçen · "
          f"{menu.distinct} farklı içerik")
    names = {**NAMES, **WIDE_NAMES, **SNACK}
    print("Ders tariflerinde pişirme kaybı uygulanmadı. Sodyuma plan dışı katkı dahildir.")
    for selected in simulate_week(schedule(request, exercise)):
        print("\n", selected.day)
        for entry in selected.candidate.entries:
            labels = [f"{names.get(line.item.fdc, line.item.label.split(' • ')[0])} {line.grams:f} g"
                      for line in entry.lines]
            print(entry.at, entry.name, "·", ", ".join(labels))
        rows = selected.preview.comparisons[selected.index]
        mg = selected.preview.sodium.totals_mg[selected.index]
        print(" · ".join(f"{r.nutrient.name} {r.nutrient.value.complete_amount:.2f} {r.target.unit}"
                         for r in rows), f"· Sodyum {D(mg.numerator)/mg.denominator:.2f} mg")


if __name__ == "__main__":
    main()
