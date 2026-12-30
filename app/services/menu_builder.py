"""Build finite meal alternatives from explicitly chosen catalog components."""
from dataclasses import dataclass
from decimal import Decimal
from itertools import product

from app.database import portions, recipes
from app.database.catalog import read_catalog
from app.database.meal import food_item, recipe_item
from app.engine.daily import Entry, validate_details
from app.engine.meal import Line
from app.engine.menu_search import MAX_TRIALS, MAX_WIDE_TRIALS


@dataclass(frozen=True)
class Food:
    fdc: str
    quantities: tuple[Decimal, ...]
    measure: str | None = None  # Exact catalog label, otherwise net grams.


@dataclass(frozen=True)
class Dish:
    recipe_id: int
    revision: int
    servings: tuple[Decimal, ...]


@dataclass(frozen=True)
class RecipeGrams:
    recipe_id: int
    revision: int
    quantities: tuple[Decimal, ...]


@dataclass(frozen=True)
class Pattern:
    name: str
    at: str
    # One selection per component, e.g. a main dish AND a side.
    components: tuple[tuple[Food | Dish | RecipeGrams, ...], ...]


def _size(patterns, wide):
    if not patterns:
        raise ValueError("En az bir öğün gerekli.")
    count = 1
    for pattern in patterns:
        validate_details(pattern.name, pattern.at)
        if not pattern.components:
            raise ValueError("Öğün bileşeni gerekli.")
        meal_count = 1
        for component in pattern.components:
            size = 0
            for option in component:
                if isinstance(option, Food):
                    if not isinstance(option.fdc, str) or not option.fdc.isascii() or not option.fdc.isdigit():
                        raise ValueError("Geçersiz FDC kimliği.")
                    values = option.quantities
                elif isinstance(option, (Dish, RecipeGrams)):
                    if any(type(v) is not int or v < 1 for v in (option.recipe_id, option.revision)):
                        raise ValueError("Tarif kimliği ve sürümü gerekli.")
                    values = option.servings if isinstance(option, Dish) else option.quantities
                else:
                    raise ValueError("Geçersiz öğün seçeneği.")
                if not values or any(not isinstance(v, Decimal) or not v.is_finite()
                                     or v <= 0 or v > 100000 or v.as_tuple().exponent < -4 for v in values):
                    raise ValueError("Miktar pozitif ve en fazla dört ondalıklı olmalı.")
                size += len(values)
            if not size:
                raise ValueError("Her bileşen için en az bir seçenek gerekli.")
            count *= size
            meal_count *= size
            if meal_count > MAX_TRIALS or count > (MAX_WIDE_TRIALS if wide is True else MAX_TRIALS):
                raise ValueError("Birleşim sınırı aşıldı. Porsiyon veya besin seçeneklerini azalt.")
    return count


def _lines(db, option, items):
    if isinstance(option, (Dish, RecipeGrams)):
        key = ("recipe", option.recipe_id)
        if key not in items:
            items[key] = recipe_item(db, recipes.load(db, option.recipe_id))
        if items[key].recipe_revision != option.revision:
            raise ValueError("Tarif sürümü değişti. Seçenekleri yeniden yükle.")
        if isinstance(option, RecipeGrams):
            return tuple(Line(items[key], n) for n in option.quantities)
        return tuple(Line(items[key], n, "porsiyon") for n in option.servings)
    key = ("food", option.fdc)
    if key not in items:
        items[key] = food_item(db, option.fdc)
    weights = option.quantities
    if option.measure is not None:
        fid, _ = portions.food(db, option.fdc)
        measures = dict(portions.measures(db, fid))
        if option.measure not in measures:
            raise ValueError("Seçilen ölçü bu besinin kataloğunda bulunamadı.")
        weights = tuple(portions.multiply(measures[option.measure], n) for n in weights)
    return tuple(Line(items[key], grams) for grams in weights)


def build_slots(patterns, *, root=None, wide=False):
    """Resolve all options in one read-only transaction before multiplying slots."""
    patterns = tuple(patterns)
    _size(patterns, wide)
    with read_catalog(root) as db:
        db.execute("BEGIN")
        return _resolve(db, patterns)


def resolve_slots(db, patterns):
    """Use the caller's read transaction when resolving locked meals alongside patterns."""
    patterns = tuple(patterns)
    _size(patterns, False)
    return _resolve(db, patterns)


def _resolve(db, patterns):
    slots, items = [], {}
    for pattern in patterns:
        groups = []
        for component in pattern.components:
            lines = tuple(line for option in component for line in _lines(db, option, items))
            if len(set(lines)) != len(lines):
                raise ValueError("Aynı bileşende tekrarlı besin ve miktar.")
            groups.append(lines)
        slots.append(tuple(Entry(pattern.name, pattern.at, lines) for lines in product(*groups)))
    return tuple(slots)
