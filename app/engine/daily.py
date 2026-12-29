"""One day of planned meals. Entries are independent of the active case."""
from dataclasses import dataclass, replace
from datetime import time
from decimal import Decimal

from app.engine.meal import Line, Meal, Nutrient, analyze, combine


def validate_details(name, at):
    if not name.strip() or not name.isprintable() or len(name) > 60:
        raise ValueError("Öğün adı 1–60 karakter olmalı.")
    if at:
        try:
            if time.fromisoformat(at).isoformat(timespec="minutes") != at:
                raise ValueError
        except ValueError:
            raise ValueError("Saati 08:30 biçiminde gir veya boş bırak.") from None


@dataclass(frozen=True)
class Entry:
    name: str
    at: str
    lines: tuple[Line, ...]

    def __post_init__(self):
        validate_details(self.name, self.at)
        if not self.lines:
            raise ValueError("Boş öğün eklenmedi.")
        object.__setattr__(self, "lines", tuple(self.lines))


@dataclass(frozen=True)
class Day:
    meals: tuple[Meal, ...]
    grams: Decimal
    nutrients: tuple[Nutrient, ...]
    energy_shares: tuple[Decimal, ...] | None


def analyze_day(entries):
    return combine_meals(tuple(analyze(entry.lines) for entry in entries))


def combine_meals(meals: tuple[Meal, ...]):
    """Use the same aggregation for fresh and already analyzed meal options."""
    if not meals:
        raise ValueError("Günlük plan boş. Önce öğün ekle.")
    nutrients = combine(meal.nutrients for meal in meals)
    energy = next((n.value.complete_amount for n in nutrients if n.code == "energy"), None)
    shares = None
    if energy is not None and energy > 0:
        shares = tuple(next(n.value.amount for n in meal.nutrients if n.code == "energy")
                       * 100 / energy for meal in meals)
    return Day(meals, sum(m.grams for m in meals), nutrients, shares)


def move_line(entries, source, target, position):
    """Move one line using zero-based indices. Drop an emptied source meal."""
    if not (0 <= source < len(entries) and 0 <= target < len(entries)) or source == target:
        raise ValueError("İki farklı öğün seç.")
    lines = entries[source].lines
    if not 0 <= position < len(lines):
        raise ValueError("Geçersiz satır.")
    result = list(entries)
    result[target] = replace(entries[target], lines=entries[target].lines + (lines[position],))
    remaining = lines[:position] + lines[position + 1:]
    if remaining:
        result[source] = replace(entries[source], lines=remaining)
    else:
        result.pop(source)
    return result
