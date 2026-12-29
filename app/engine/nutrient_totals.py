"""Shared nutrient sums. Gaps are one-based input positions."""
from dataclasses import dataclass
from decimal import Decimal as D, InvalidOperation


@dataclass(frozen=True)
class Value:
    amount: D | None
    gaps: tuple
    size: int

    @property
    def coverage(self):
        return D(100) * (self.size - len(self.gaps)) / self.size

    @property
    def complete_amount(self):
        """Only expose a total when all rows have a known contribution."""
        return None if self.gaps else self.amount

    def per100(self, grams):
        mass = _mass(grams)
        return Value(None if self.amount is None else self.amount * 100 / mass,
                     self.gaps, self.size)


def _mass(grams):
    try:
        mass = D(str(grams))
    except InvalidOperation as exc:
        raise ValueError("Pozitif ve sonlu gram gerekli.") from exc
    if not mass.is_finite() or mass <= 0:
        raise ValueError("Pozitif ve sonlu gram gerekli.")
    return mass


def contribution(per_100g, grams):
    """Convert a reported amount to Decimal before scaling, preserving unknowns."""
    mass = _mass(grams)
    if per_100g is None:
        return None
    amount = D(str(per_100g))
    if not amount.is_finite() or amount < 0:
        raise ValueError("Geçersiz besin verisi.")
    return amount * mass / 100


def total(values):
    gaps = []
    amount = D(0)
    size = 0
    for size, value in enumerate(values, 1):
        if value is None:
            gaps.append(size)
        else:
            if not value.is_finite() or value < 0:
                raise ValueError("Geçersiz besin verisi.")
            amount += value
    if not size:
        raise ValueError("Besin seçilmedi.")
    return Value(None if len(gaps) == size else amount, tuple(gaps), size)
