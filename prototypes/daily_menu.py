"""Run with python -B -m prototypes.daily_menu. Fictional values only."""
from dataclasses import replace
from decimal import Decimal as D

from app.engine.meal import Nutrient
from app.engine.nutrient_totals import total
from app.engine.targets import Target
from app.services.menu_daily import simulate_day
from prototypes.sodium_menu import DAY, example as sodium_example


def example():
    request, exercise = sodium_example()
    # Reported energy is a separate input, not reconstructed from the macros.
    data = {
        "A": (400, 20, 50, 13), "B": (450, 15, 60, 16),
        "C": (600, 25, 80, 20), "D": (650, 35, 85, 19),
        "E": (700, 35, 90, 22), "F": (800, 30, 100, 31),
        "G": (750, 30, 90, 28),
    }
    columns = (("energy", "Enerji", "kcal"), ("protein", "Protein", "g"),
               ("carb_total", "Toplam KH", "g"), ("fat", "Yağ", "g"))

    def enrich(entry):
        line, = entry.lines
        item = line.item
        extra = tuple(Nutrient(*column, total([D(value)]))
                      for column, value in zip(columns, data[item.fdc], strict=True))
        return replace(entry, lines=(replace(line, item=replace(item, nutrients=item.nutrients + extra)),))

    slots = tuple(tuple(map(enrich, options)) for options in request.slots)
    targets = (Target("energy", "kcal", D(1750), D(1750)),
               Target("protein", "g", D(80), D(90)),
               Target("carb_total", "g", D(220), D(225)),
               Target("fat", "g", D(55), D(60)))
    return (replace(request, slots=slots, targets=targets, catalog_version="synthetic-v2",
                    rules_version="exercise-v2"),
            replace(exercise, source="Kurgusal çoklu hedef denemesi S9"))


def main():
    print("Kurgusal eğitim hesabı · Beslenme önerisi değildir.")
    for required in ((), ("protein",)):
        result = simulate_day(*example(), day=DAY, required=required)
        menu = result.sodium.menu
        print("Bağlayıcı sınırlar · Sodyum" + (" ve protein" if required else ""))
        print(f"{menu.checked} aday · {menu.incomplete} eksik · {menu.violations} sınır ihlali · "
              f"{menu.distinct} farklı sonuç")
        for candidate, mg, rows in zip(menu.candidates, result.sodium.totals_mg,
                                       result.comparisons, strict=True):
            print(" / ".join(e.lines[0].item.label for e in candidate.entries), f"· Sodyum {mg} mg")
            for row in rows:
                t = row.target
                goal = str(t.low) if t.low == t.high else f"{t.low}–{t.high}"
                print(f"  {row.nutrient.name} {row.nutrient.value.complete_amount} {t.unit} · "
                      f"Hedef {goal} {t.unit} · {row.status} · Fark {row.difference:+} {t.unit}")


if __name__ == "__main__":
    main()
