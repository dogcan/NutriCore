"""Synthetic full-day exercise with explicit targets and a separate sodium budget."""
from dataclasses import dataclass, replace
from decimal import Decimal
from fractions import Fraction

from app.engine.daily import analyze_day
from app.engine.menu_search import UNLIMITED, Rule
from app.engine.targets import Comparison, compare
from app.services.menu_sodium import SodiumPreview, simulate


UNITS = {"energy": "kcal", "protein": "g", "carb_total": "g", "fat": "g"}


@dataclass(frozen=True)
class DailyPreview:
    sodium: SodiumPreview
    required: frozenset[str]
    comparisons: tuple[tuple[Comparison, ...], ...]


def simulate_day(request, exercise, *, day, required=(), control=UNLIMITED):
    """Require complete data for all targets. Only selected ranges are binding."""
    required = frozenset(required)
    if {t.code: t.unit for t in request.targets} != UNITS or not required <= UNITS.keys():
        raise ValueError("Enerji (kcal), protein, toplam karbonhidrat ve yağ (g) hedeflerini kontrol et.")
    rules = list(request.rules)
    positions = []
    for t in request.targets:
        # A nonnegative lower bound makes complete data mandatory even when
        # the target only ranks candidates. Missing values never become zero.
        low = t.low if t.code in required else Decimal(0)
        positions.append(len(rules))
        rules.append(Rule(f"day:{t.code}:low", t.code, t.unit, ">=", low))
        if t.code in required:
            rules.append(Rule(f"day:{t.code}:high", t.code, t.unit, "<=", t.high))
    result = simulate(replace(request, rules=tuple(rules)), exercise, day=day, control=control)
    rows = []
    for candidate in result.menu.candidates:
        comparisons = tuple(compare(analyze_day(candidate.entries), request.targets))
        for row, distance, index in zip(comparisons, candidate.distances, positions, strict=True):
            if row.difference is None or distance is None:
                raise ValueError("Eksik günlük hedef karşılaştırması.")
            # Fraction and Decimal may differ in the last digit for servings.
            # A different in/out decision must never reach the preview.
            exact = candidate.amounts[index]
            if ((row.difference < 0) != (exact < Fraction(row.target.low))
                    or (row.difference > 0) != (exact > Fraction(row.target.high))):
                raise ValueError(f"Günlük hedef denetimi uyuşmuyor: {row.target.code}")
        rows.append(comparisons)
    control.check()
    return DailyPreview(result, required, tuple(rows))
