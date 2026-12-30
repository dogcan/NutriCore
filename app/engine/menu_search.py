"""Bounded exact search over an explicitly supplied teaching catalog.

No clinical defaults, profile inference, persistence or automatic application.
"""
from bisect import bisect_left, bisect_right
from collections import Counter
from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass
from decimal import Decimal
from itertools import product
from math import isfinite
from operator import ge, gt, le, lt
from time import monotonic

from app.engine.daily import Entry, combine_meals
from app.engine.meal import analyze


OPERATORS = {"<": lt, "<=": le, ">": gt, ">=": ge}
MAX_TRIALS = 25_000
MAX_WIDE_TRIALS = 250_000
MAX_INDEX_SIZE = 512


@dataclass(frozen=True)
class SearchControl:
    """One cooperative cancellation signal and absolute monotonic deadline per operation."""
    cancelled: Callable[[], bool] | None = None
    deadline: float | None = None

    def __post_init__(self):
        if self.cancelled is not None and not callable(self.cancelled):
            raise ValueError("İptal denetimi çağrılabilir olmalı.")
        if self.deadline is not None and (type(self.deadline) not in (float, int)
                                          or not isfinite(self.deadline)):
            raise ValueError("Arama bitiş zamanı sonlu olmalı.")

    def check(self):
        if self.cancelled is not None and self.cancelled():
            raise CancelledError("Menü araması iptal edildi.")
        if self.deadline is not None and monotonic() >= self.deadline:
            raise TimeoutError("Menü araması için ayrılan süre doldu.")


UNLIMITED = SearchControl()


@dataclass(frozen=True)
class Rule:
    key: str
    code: str
    unit: str
    sign: str
    limit: Decimal
    meal: int | None = None  # None for the day, otherwise a one-based slot.

    def __post_init__(self):
        if not all(isinstance(s, str) and s.strip() == s and s for s in
                   (self.key, self.code, self.unit, self.sign)) or self.sign not in OPERATORS:
            raise ValueError("Kural kimliği, öge, birim veya karşılaştırma işareti geçersiz.")
        if not isinstance(self.limit, Decimal) or not self.limit.is_finite() or self.limit < 0:
            raise ValueError("Sınır sonlu ve negatif olmayan bir Decimal olmalı.")
        if self.meal is not None and (type(self.meal) is not int or self.meal < 1):
            raise ValueError("Öğün sırası 1 ile başlamalı.")


@dataclass(frozen=True)
class Interval:
    code: str
    unit: str
    meal: int | None
    lower: Rule | None
    upper: Rule | None

    def accepts(self, amount):
        return all(OPERATORS[r.sign](amount, r.limit) for r in (self.lower, self.upper) if r)


def intersect(rules):
    """Keep the tightest endpoints and their provenance. Never mix periods."""
    groups, units, keys = {}, {}, set()
    for rule in rules:
        if not isinstance(rule, Rule):
            raise ValueError("Geçersiz kural.")
        if rule.key in keys:
            raise ValueError(f"Tekrarlı kural: {rule.key}")
        keys.add(rule.key)
        if units.setdefault(rule.code, rule.unit) != rule.unit:
            raise ValueError(f"Birim uyuşmuyor: {rule.code}")
        groups.setdefault((rule.code, rule.meal), []).append(rule)
    if not groups:
        raise ValueError("En az bir kural gerekli.")
    result = []
    for (code, meal), group in groups.items():
        lower = max((r for r in group if r.sign.startswith(">")),
                    key=lambda r: (r.limit, r.sign == ">"), default=None)
        upper = min((r for r in group if r.sign.startswith("<")),
                    key=lambda r: (r.limit, r.sign == "<="), default=None)
        interval = Interval(code, units[code], meal, lower, upper)
        if upper and lower and (lower.limit > upper.limit or
                               (lower.limit == upper.limit and not interval.accepts(lower.limit))):
            raise ValueError(f"Çelişen kurallar: {lower.key} {lower.sign} {lower.limit}, "
                             f"{upper.key} {upper.sign} {upper.limit} {upper.unit}")
        if upper and upper.limit == 0 and upper.sign == "<":
            raise ValueError(f"Negatif olmayan öge için çelişki: {upper.key}")
        result.append(interval)
    return tuple(result)


@dataclass(frozen=True)
class SearchResult:
    checked: int
    matches: tuple[tuple[Entry, ...], ...]
    incomplete: int
    violations: int
    failures: tuple[tuple[str, int], ...]


def _index(values):
    """Each bit identifies an option in the original last-meal order."""
    ordered = sorted((value, pos) for pos, value in enumerate(values))
    masks = [0]
    for _, pos in ordered:
        masks.append(masks[-1] | (1 << pos))
    return [value for value, _ in ordered], masks


def _screen(slots, analyzed, intervals, rules, failures, control):
    """Skip whole sets of endings. Fall back for incomplete or mixed data."""
    last = slots[-1]
    if len(last) > MAX_INDEX_SIZE or len(last) < 2 or any(i.meal for i in intervals):
        yield from product(*slots)
        return
    definitions, amounts = {}, {}
    for key, meal in analyzed.items():
        control.check()
        row = {}
        for n in meal.nutrients:
            # Preserve the reference path's errors for mixed definitions.
            definition = n.name, n.unit
            if definitions.setdefault(n.code, definition) != definition:
                yield from product(*slots)
                return
            row[n.code] = n.value.complete_amount
        if any(row.get(i.code) is None or definitions[i.code][1] != i.unit for i in intervals):
            yield from product(*slots)
            return
        amounts[key] = row
    indexes = {i.code: _index(amounts[id(e)][i.code] for e in last) for i in intervals}
    for prefix in product(*slots[:-1]):
        # An entire prefix may be rejected without yielding a single candidate.
        control.check()
        sums = {code: sum((amounts[id(e)][code] for e in prefix), Decimal(0)) for code in indexes}
        allowed = (1 << len(last)) - 1
        for rule in rules:
            values, masks = indexes[rule.code]
            # Add in the same order as total(). Subtracting the prefix from
            # the limit instead can change a Decimal boundary decision.
            bisect = bisect_left if rule.sign in ("<", ">=") else bisect_right
            position = bisect(values, rule.limit, key=sums[rule.code].__add__)
            rejected = masks[position]
            if rule.sign in ("<", "<="):
                rejected ^= masks[-1]
            if rejected:
                failures[rule.key] += rejected.bit_count()
                allowed &= ~rejected
        while allowed:
            bit = allowed & -allowed
            yield (*prefix, last[bit.bit_length() - 1])
            allowed ^= bit


def search(slots, rules, *, wide=False, indexed=True, control=UNLIMITED):
    """Each slot contains whole meal alternatives. A singleton locks the meal."""
    control.check()
    rules = tuple(rules)
    intervals = intersect(rules)
    slots = tuple(tuple(options) for options in slots)
    if not slots or any(not options for options in slots):
        raise ValueError("Her öğünde en az bir seçenek gerekli.")
    count = 1
    for options in slots:
        count *= len(options)
        if count > (MAX_WIDE_TRIALS if wide is True else MAX_TRIALS):
            raise ValueError("Deneme sınırı aşıldı. Arama yapılmadı.")
        if any(not isinstance(e, Entry) for e in options):
            raise ValueError("Geçersiz öğün seçeneği.")
        if len({(e.name, e.at) for e in options}) != 1:
            raise ValueError("Aynı öğünün seçenekleri aynı ad ve saati taşımalı.")
    if any(i.meal and i.meal > len(slots) for i in intervals):
        raise ValueError("Kuralın bağlı olduğu öğün yok.")

    matches, failures = [], Counter()
    incomplete = 0
    analyzed = {}
    for slot in slots:
        for entry in slot:
            control.check()
            analyzed[id(entry)] = analyze(entry.lines)
    candidates = (_screen(slots, analyzed, intervals, rules, failures, control)
                  if indexed else product(*slots))
    for entries in candidates:
        control.check()
        day = combine_meals(tuple(analyzed[id(e)] for e in entries))
        values = {}
        missing = False
        for interval in intervals:
            group = day if interval.meal is None else day.meals[interval.meal - 1]
            n = next((n for n in group.nutrients if n.code == interval.code), None)
            if n and n.unit != interval.unit:
                raise ValueError(f"Birim uyuşmuyor: {interval.code}")
            value = n.value.complete_amount if n else None
            if value is None:
                missing = True
                failures[f"eksik:{interval.meal or 'gün'}:{interval.code}"] += 1
            else:
                values[interval.code, interval.meal] = value
        if missing:
            incomplete += 1
            continue
        if not all(i.accepts(values[i.code, i.meal]) for i in intervals):
            for r in rules:
                if not OPERATORS[r.sign](values[r.code, r.meal], r.limit):
                    failures[r.key] += 1
            continue
        # Recheck the original constraints without relying on merged endpoints.
        if any(not OPERATORS[r.sign](values[r.code, r.meal], r.limit) for r in rules):
            raise ValueError("Birleşik ve özgün kurallar uyuşmuyor.")
        if len(matches) >= MAX_TRIALS:
            raise ValueError("Uygun aday sınırı aşıldı. Aramayı daralt.")
        matches.append(entries)
    control.check()
    violations = count - incomplete - len(matches)
    return SearchResult(count, tuple(matches), incomplete, violations, tuple(sorted(failures.items())))
