"""Single meal, independent of the UI, storage and clinical targets."""
from dataclasses import dataclass, replace
from decimal import Decimal as D

from app.engine.nutrient_totals import Value, total


@dataclass(frozen=True)
class Nutrient:
    code: str
    name: str
    unit: str
    value: Value


@dataclass(frozen=True)
class Item:
    label: str
    basis_g: D
    nutrients: tuple[Nutrient, ...]
    servings: int = 1
    fdc: str | None = None
    source: str = ""
    recipe_id: int | None = None
    recipe_revision: int | None = None
    ingredients: tuple[tuple[str, str, D], ...] = ()

    @property
    def serving_grams(self):
        return self.basis_g / self.servings

    def __post_init__(self):
        if not self.basis_g.is_finite() or self.basis_g <= 0:
            raise ValueError("Geçersiz temel ağırlık.")
        if type(self.servings) is not int or self.servings < 1:
            raise ValueError("Geçersiz porsiyon sayısı.")
        if not self.nutrients or len({n.code for n in self.nutrients}) != len(self.nutrients):
            raise ValueError("Boş veya tekrarlı besin ögesi.")
        for n in self.nutrients:
            v = n.value
            if (v.size < 1 or len(set(v.gaps)) != len(v.gaps)
                    or any(not 1 <= i <= v.size for i in v.gaps)
                    or (v.amount is None) != (len(v.gaps) == v.size)
                    or (v.amount is not None and (not v.amount.is_finite() or v.amount < 0))):
                raise ValueError("Geçersiz besin değeri veya veri kapsamı.")


@dataclass(frozen=True)
class Line:
    item: Item
    quantity: D
    unit: str = "g"

    def __post_init__(self):
        if self.unit not in ("g", "porsiyon") or not self.quantity.is_finite() or self.quantity <= 0:
            raise ValueError("Pozitif gram veya porsiyon gir.")
        if self.grams > 100000:
            raise ValueError("Satır miktarı 100000 gramı aşamaz.")

    @property
    def grams(self):
        if self.unit == "g":
            return self.quantity
        return self.item.basis_g * self.quantity / self.item.servings

    def contributions(self):
        return tuple(replace(n, value=self.scaled(n.value)) for n in self.item.nutrients)

    def scaled(self, value):
        if value.amount is None:
            return value
        divisor = self.item.basis_g if self.unit == "g" else self.item.servings
        return replace(value, amount=value.amount * self.quantity / divisor)


@dataclass(frozen=True)
class Meal:
    grams: D
    nutrients: tuple[Nutrient, ...]


def analyze(lines):
    """Count incomplete meal lines once, retaining their known contributions."""
    lines = tuple(lines)
    if not lines:
        raise ValueError("Öğüne önce besin veya tarif ekle.")
    groups = [line.contributions() for line in lines]
    return Meal(sum(line.grams for line in lines), combine(groups))


def combine(groups):
    """Sum contributions, flagging incomplete groups by their one-based position."""
    definitions = {}
    rows = []
    for group in groups:
        row = {}
        for n in group:
            definition = (n.name, n.unit)
            if definitions.setdefault(n.code, definition) != definition:
                raise ValueError(f"Öge adı veya birimi uyuşmuyor: {n.code}")
            row[n.code] = n.value
        rows.append(row)
    result = []
    for code, (name, unit) in definitions.items():
        values = [row.get(code) for row in rows]
        known = total(v.amount if v is not None else None for v in values)
        gaps = tuple(i for i, v in enumerate(values, 1) if v is None or v.gaps)
        result.append(Nutrient(code, name, unit, replace(known, gaps=gaps)))
    return tuple(result)
