"""Compare planned daily amounts with explicit, unit-matched targets."""
from dataclasses import dataclass
from decimal import Decimal as D

from app.engine.daily import Day
from app.engine.meal import Nutrient


@dataclass(frozen=True)
class Target:
    code: str
    unit: str
    low: D
    high: D

    def __post_init__(self):
        if not self.low.is_finite() or not self.high.is_finite() or not 0 <= self.low <= self.high:
            raise ValueError("Hedef sınırları sonlu, negatif olmayan ve sıralı olmalı.")


@dataclass(frozen=True)
class Comparison:
    nutrient: Nutrient
    target: Target
    status: str
    difference: D | None
    percent: D | None


def compare(day: Day, targets):
    """Difference is signed distance to the nearest bound, zero inside the interval."""
    by_code = {n.code: n for n in day.nutrients}
    result = []
    seen = set()
    for t in targets:
        if t.code in seen:
            raise ValueError(f"Tekrarlı hedef: {t.code}")
        seen.add(t.code)
        n = by_code.get(t.code)
        if n is None or n.unit != t.unit:
            raise ValueError(f"Plan ögesi veya birimi uyuşmuyor: {t.code} ({t.unit})")
        amount = n.value.complete_amount
        if amount is None:
            status = "veri yok" if n.value.amount is None else "eksik veri"
            result.append(Comparison(n, t, status, None, None))
            continue
        difference = amount - min(max(amount, t.low), t.high)
        if difference < 0:
            status = "altında"
        elif difference > 0:
            status = "üstünde"
        else:
            status = "eşit" if t.low == t.high else "aralıkta"
        percent = amount * 100 / t.low if t.low == t.high and t.low > 0 else None
        result.append(Comparison(n, t, status, difference, percent))
    if not result:
        raise ValueError("En az bir hedef gerekli.")
    return tuple(result)
