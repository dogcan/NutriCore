"""S12. Fixed synthetic targets, no personal data or treatment recommendations."""
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from app.engine.targets import Target
from app.services.menu_daily import simulate_day
from prototypes.turkish_menu import DAY, expanded


SCENARIOS = (
    ((1750, 1750), (80, 90), (220, 225), (55, 60)),
    ((1550, 1600), (75, 85), (185, 205), (45, 55)),
    ((1850, 1900), (90, 100), (225, 245), (60, 70)),
    ((2200, 2250), (100, 110), (260, 280), (65, 75)),
)


def run(request, exercise, ranges):
    targets = tuple(Target(t.code, t.unit, Decimal(low), Decimal(high))
                    for t, (low, high) in zip(request.targets, ranges, strict=True))
    return simulate_day(replace(request, targets=targets), exercise, day=DAY,
                        required={t.code for t in targets})


def main():
    with TemporaryDirectory() as folder:
        request, exercise = expanded(Path(folder), wide=True)
    print("S12 · Kurgusal arama denemesi · Beslenme önerisi değildir.")
    print("Enerji (kcal), protein, toplam karbonhidrat, yağ (g) ve sodyum sınırları bağlayıcı.")
    for ranges in SCENARIOS:
        start = perf_counter()
        result = run(request, exercise, ranges)
        menu = result.sodium.menu
        elapsed = perf_counter() - start
        valid = menu.checked - menu.incomplete - menu.violations
        print(f"{ranges} · {menu.checked} birleşim · {menu.incomplete} eksik · {valid} geçen · "
              f"{menu.distinct} farklı içerik · {elapsed:.3f} s")


if __name__ == "__main__":
    main()
