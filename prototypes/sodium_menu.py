"""Run from the repository root with python -B -m prototypes.sodium_menu."""
from datetime import date
from decimal import Decimal as D

from app.clinical.menu_sodium import SodiumExercise
from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.services.menu_preview import Request
from app.services.menu_sodium import simulate


DAY = date(2026, 12, 30)


def example():
    def slot(name, at, pairs):
        options = []
        for code, mg in pairs:
            value = total([D(mg) if mg is not None else None])
            item = Item(code, D(100), (Nutrient("na", "Sodyum", "mg", value),),
                        fdc=code, source="synthetic-v1")
            options.append(Entry(name, at, (Line(item, D(100)),)))
        return tuple(options)

    slots = (slot("Sabah", "08:00", [("A", 300), ("B", 500)]),
             slot("Öğle", "12:30", [("C", 400), ("D", 600)]),
             slot("Akşam", "19:00", [("E", 500), ("F", 700), ("G", None)]))
    allowed = frozenset((code, "synthetic-v1") for code in "ABCDEFG")
    request = Request("demo", "rev1", "synthetic-v1", "exercise-v1", slots, (), allowed, frozenset())
    exercise = SodiumExercise("demo", "rev1", DAY, age=45, scope=True, eligible=True,
                              matched=True, exclusions_reviewed=True, standard_salt=True,
                              outside_only=True, extra_salt_g="1", upper_mg="2000", sign="<",
                              source="Kurgusal sınır denemesi S8", approved=True)
    return request, exercise


def main():
    result = simulate(*example(), day=DAY)
    menu = result.menu
    print("Kurgusal eğitim örneği · Yalnız sodyum hesabı · Beslenme önerisi değildir.")
    print(f"{result.source} · Günlük sınır {result.budget.sign} {result.budget.upper_mg} mg")
    print(f"{menu.checked} aday · {menu.incomplete} eksik · {menu.violations} sınır ihlali · "
          f"{menu.distinct} farklı sonuç")
    for candidate, amount in zip(menu.candidates, result.totals_mg, strict=True):
        codes = " / ".join(e.lines[0].item.label for e in candidate.entries)
        print(f"{codes} · Plan {candidate.amounts[-1]} mg + dış katkı "
              f"{result.budget.outside_mg} mg = {amount} mg")


if __name__ == "__main__":
    main()
