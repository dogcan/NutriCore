"""Exact ingredient quantities from reviewed, single-level menu snapshots."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from fractions import Fraction
from math import ceil


@dataclass(frozen=True)
class PurchaseBasis:
    """Net grams in this catalog preparation per measured raw purchase."""
    fdc: str
    source: str
    net_g: Decimal
    raw_g: Decimal
    evidence: str
    package_g: Decimal | None = None  # Raw product per package, excluding packaging.

    def __post_init__(self):
        if not all(isinstance(s, str) and s.strip() for s in (self.fdc, self.source, self.evidence)):
            raise ValueError("Satın alma dönüşümü için besin, kaynak ve dayanak gerekli.")
        weights = (self.net_g, self.raw_g)
        if self.package_g is not None:
            weights += (self.package_g,)
        if any(not isinstance(g, Decimal) or not g.is_finite() or g <= 0 for g in weights):
            raise ValueError("Dönüşüm ve paket ağırlıkları pozitif ve sonlu gram olmalı.")


@dataclass(frozen=True)
class Contribution:
    day: date
    meal: str
    line: int
    recipe_id: int | None
    revision: int | None
    net_g: Fraction


@dataclass(frozen=True)
class Ingredient:
    fdc: str
    source: str
    contributions: tuple[Contribution, ...]
    basis: PurchaseBasis | None

    @property
    def net_g(self):
        return sum(c.net_g for c in self.contributions)

    @property
    def raw_g(self):
        if self.basis is not None:
            return self.net_g * Fraction(self.basis.raw_g) / Fraction(self.basis.net_g)

    @property
    def packages(self):
        if self.basis is not None and self.basis.package_g is not None:
            return ceil(self.raw_g / Fraction(self.basis.package_g))


def _parts(line):
    item = line.item
    # Gram inputs are relative to the finished yield, not the raw input sum.
    divisor = item.basis_g if line.unit == "g" else item.servings
    scale = Fraction(line.quantity) / Fraction(divisor)
    if item.fdc:
        yield (item.fdc, item.source), Fraction(item.basis_g) * scale
    else:
        if not item.ingredients:
            raise ValueError("Tarifin malzemeleri eksik.")
        for fdc, source, grams in item.ingredients:
            yield (fdc, source), Fraction(grams) * scale


def ingredients(days, *, bases=()):
    """Group reviewed (date, entries) pairs by identity, release and preparation."""
    conversions = {}
    for basis in bases:
        key = basis.fdc, basis.source
        if key in conversions:
            raise ValueError("Aynı besin ve kaynak için birden çok satın alma dönüşümü.")
        conversions[key] = basis
    groups = defaultdict(list)
    for day, entries in days:
        for entry in entries:
            for position, line in enumerate(entry.lines, 1):
                for key, grams in _parts(line):
                    if grams <= 0 or not all(s.strip() for s in key):
                        raise ValueError("Malzeme miktarı veya kaynağı geçersiz.")
                    groups[key].append(Contribution(day, entry.name, position, line.item.recipe_id,
                                                    line.item.recipe_revision, grams))
    return tuple(Ingredient(*key, tuple(groups[key]), conversions.get(key)) for key in sorted(groups))
