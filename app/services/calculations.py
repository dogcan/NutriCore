"""Typed, UI-independent calculations for fictional cases and daily plans."""
from dataclasses import dataclass, field, replace
from decimal import Decimal

from app.clinical.targets import case_targets
from app.engine.anthropometry import bmi_decimal, classify_bmi
from app.engine.daily import Day, Entry, analyze_day
from app.engine.exchange import propose
from app.engine.meal import Item, Line, Meal, Nutrient, analyze
from app.engine.nutrient_totals import Value
from app.engine.targets import compare
from app.models.case import Case


@dataclass(frozen=True)
class BodySummary:
    bmi: Decimal
    category: str


def body_summary(case: Case) -> BodySummary:
    return BodySummary(bmi_decimal(case.patient), classify_bmi(case.patient))


@dataclass(frozen=True)
class MealReport:
    meal: Meal
    per100: tuple[Nutrient, ...]
    contributions: tuple[tuple[Nutrient, ...], ...]


def meal_report(lines) -> MealReport:
    snapshot = tuple(lines)
    meal = analyze(snapshot)
    per100 = tuple(replace(n, value=n.value.per100(meal.grams)) for n in meal.nutrients)
    contributions = tuple(line.contributions() for line in snapshot)
    return MealReport(meal, per100, contributions)


@dataclass(frozen=True)
class Change:
    nutrient: Nutrient
    before: Value | None
    after: Value | None
    difference: Decimal | None


def changes(before: Day, after: Day) -> tuple[Change, ...]:
    old = {n.code: n for n in before.nutrients}
    new = {n.code: n for n in after.nutrients}
    rows = []
    for code, n in (old | new).items():
        left = old[code].value if code in old else None
        right = new[code].value if code in new else None
        delta = None
        if left and right:
            if old[code].unit != n.unit or old[code].name != n.name:
                raise ValueError(f"Öge adı veya birimi uyuşmuyor: {code}")
            if left.complete_amount is not None and right.complete_amount is not None:
                delta = right.amount - left.amount
        rows.append(Change(n, left, right, delta))
    return tuple(rows)


@dataclass(frozen=True)
class PlanReport:
    entries: tuple[Entry, ...]
    day: Day = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, "entries", tuple(self.entries))
        object.__setattr__(self, "day", analyze_day(self.entries))

    def compare_targets(self, targets):
        return compare(self.day, targets)

    def compare_case(self, case, preferences, *, stress):
        targets = case_targets(case, preferences, stress=stress)
        return self.compare_targets(targets)

    def preview(self, meal: int, row: int, target: Item, code: str | None = None):
        if not 0 <= meal < len(self.entries):
            raise ValueError("Öğün bulunamadı.")
        entry = self.entries[meal]
        if not 0 <= row < len(entry.lines):
            raise ValueError("Satır bulunamadı.")
        lines = list(entry.lines)
        lines[row] = propose(lines[row], target, code)
        candidate = list(self.entries)
        candidate[meal] = replace(entry, lines=tuple(lines))
        updated = PlanReport(tuple(candidate))
        return Preview(updated, lines[row], changes(self.day, updated.day))


@dataclass(frozen=True)
class Preview:
    plan: PlanReport
    replacement: Line
    differences: tuple[Change, ...]
