"""Compare independent constraints without making a prescription."""
from dataclasses import dataclass
from decimal import Decimal as D
from app.engine.macros import feasible, number


@dataclass(frozen=True)
class Comparison:
    grams: tuple
    macro: tuple
    overlap: tuple | None
    reference: bool


def compare_protein(kg, energy, bounds, low, high=None):
    mass, kcal, lower = map(number, (kg, energy, low))
    upper = lower if high is None else number(high)
    if not (0 < mass <= 500 and 0 < kcal <= 20000 and 0 < lower <= upper <= 5):
        raise ValueError("Girdi sınırlarını kontrol et. kg 0–500, kcal 0–20000, g/kg 0–5. Sıfır kabul edilmez.")
    a,b = feasible(bounds)[1]
    macro = (kcal*a/400, kcal*b/400)
    grams = (mass*lower, mass*upper)
    left, right = max(grams[0],macro[0]), min(grams[1],macro[1])
    return Comparison(grams, macro, (left,right) if high is not None and left<=right else None,
                      high is None)
