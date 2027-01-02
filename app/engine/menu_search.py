"""Bounded exact search over an explicitly supplied teaching catalog.

No clinical defaults, profile inference, persistence or automatic application.
"""
from bisect import bisect_left, bisect_right
from collections import Counter
from collections.abc import Callable
from concurrent.futures import CancelledError
from dataclasses import dataclass, field, replace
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

# Complete, rejected combinations grouped by the exact set of failed nutrients.
FailureGroups = tuple[tuple[tuple[str, ...], int], ...]
# Disjoint sets of rule keys and the number of combinations failing each set.
RuleGroups = tuple[tuple[tuple[str, ...], int], ...]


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
class SingleFailure:
    rule: Rule
    count: int
    closest: Decimal


@dataclass(frozen=True)
class DailyFailure:
    """Complete days passing every meal bound, grouped by the exact daily failures."""
    count: int
    bounds: tuple[tuple[str, Decimal, Decimal], ...]  # rule key, minimum and maximum in this group


@dataclass
class _Rejections:
    failures: Counter = field(default_factory=Counter)
    groups: Counter = field(default_factory=Counter)
    overlaps: Counter = field(default_factory=Counter)
    daily: dict[tuple[str, ...], DailyFailure] = field(default_factory=dict)
    singles: dict[str, SingleFailure] = field(default_factory=dict)

    def single(self, rule, value, count=1):
        previous = self.singles.get(rule.key)
        if previous:
            count += previous.count
            closest = min if rule.sign.startswith("<") else max
            value = closest(previous.closest, value)
        self.singles[rule.key] = SingleFailure(rule, count, value)

    def daily_group(self, bounds, count=1):
        keys = tuple(key for key, _, _ in bounds)
        previous = self.daily.get(keys)
        if previous:
            count += previous.count
            bounds = tuple((key, min(low, a), max(high, b))
                           for (key, low, high), (_, a, b) in zip(bounds, previous.bounds, strict=True))
        self.daily[keys] = DailyFailure(count, bounds)


@dataclass(frozen=True)
class OptionCounts:
    """Disjoint outcomes for the whole meal options left after catalog review."""
    missing: int
    outside: int
    unmatched: int
    usable: int


def _option_counts(slots, analyzed, intervals, matches, control):
    # Entry objects stay alive in slots. A portion can occur in many matched days.
    used = [set() for _ in slots]
    for entries in matches:
        control.check()
        for ids, entry in zip(used, entries, strict=True):
            ids.add(id(entry))
    for meal, (slot, ids) in enumerate(zip(slots, used, strict=True), 1):
        required = {i.code for i in intervals if i.meal in (None, meal)}
        local = [i for i in intervals if i.meal == meal]
        missing = outside = unmatched = usable = 0
        for entry in slot:
            control.check()
            if id(entry) in ids:
                usable += 1
                continue
            values = {n.code: n.value.complete_amount for n in analyzed[id(entry)].nutrients
                      if n.code in required}
            if any(values.get(code) is None for code in required):
                missing += 1
            elif any(not i.accepts(values[i.code]) for i in local):
                outside += 1
            else:
                unmatched += 1
        yield OptionCounts(missing, outside, unmatched, usable)


@dataclass(frozen=True)
class SearchResult:
    checked: int
    matches: tuple[tuple[Entry, ...], ...]
    incomplete: int
    violations: int
    failures: tuple[tuple[str, int], ...]
    failure_groups: FailureGroups
    single_failures: tuple[SingleFailure, ...]
    meal_options: tuple[OptionCounts, ...]
    rule_overlaps: RuleGroups = ()
    daily_failures: tuple[DailyFailure, ...] = ()


def _index(values):
    """Each bit identifies an option in the original last-meal order."""
    ordered = sorted((value, pos) for pos, value in enumerate(values))
    masks = [0]
    for _, pos in ordered:
        masks.append(masks[-1] | (1 << pos))
    return [value for value, _ in ordered], masks


def _partition(rejected):
    """Partition last-meal choices by the exact set of failed nutrients or rules."""
    parts = {}
    for code, mask in sorted(rejected.items()):
        # Existing parts are disjoint. Split off the overlap with this code.
        for codes, previous in tuple(parts.items()):
            overlap = previous & mask
            if not overlap:
                continue
            if overlap == previous:
                del parts[codes]
            else:
                parts[codes] = previous ^ overlap
            parts[(*codes, code)] = overlap
            mask ^= overlap
        if mask:
            parts[(code,)] = mask
    return parts


def _positions(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def _screen(slots, analyzed, intervals, rules, counts, control):
    """Skip whole sets of endings. Fall back for incomplete or mixed data."""
    last = slots[-1]
    if len(last) > MAX_INDEX_SIZE or len(last) < 2:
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
    daily = [i.code for i in intervals if i.meal is None]
    daily_codes = {r.key: r.code for r in rules if r.meal is None}
    indexed = {i.code for i in intervals if i.meal in (None, len(slots))}
    indexes = {code: _index(amounts[id(e)][code] for e in last) for code in indexed}
    all_endings = (1 << len(last)) - 1
    for prefix in product(*slots[:-1]):
        # An entire prefix may be rejected without yielding a single candidate.
        control.check()
        sums = {code: sum((amounts[id(e)][code] for e in prefix), Decimal(0)) for code in daily}
        allowed = all_endings
        meal_pass = all_endings
        by_code = {}
        by_rule = []
        multiple = 0
        for rule in rules:
            if rule.meal is not None and rule.meal < len(slots):
                value = amounts[id(prefix[rule.meal - 1])][rule.code]
                rejected = 0 if OPERATORS[rule.sign](value, rule.limit) else all_endings
            else:
                values, masks = indexes[rule.code]
                # Daily totals preserve total()'s Decimal addition order.
                # A last-meal rule compares the unmodified meal amount.
                key = sums[rule.code].__add__ if rule.meal is None else None
                bisect = bisect_left if rule.sign in ("<", ">=") else bisect_right
                position = bisect(values, rule.limit, key=key)
                rejected = masks[position]
                if rule.sign in ("<", "<="):
                    rejected ^= all_endings
            if rejected:
                if rule.meal is not None:
                    meal_pass &= ~rejected
                counts.failures[rule.key] += rejected.bit_count()
                by_code[rule.code] = by_code.get(rule.code, 0) | rejected
                # Track overlapping rules before merging daily and meal scopes.
                multiple |= rejected & ~allowed
                by_rule.append((rule, rejected))
                allowed &= ~rejected
        if meal_pass != allowed:
            # Filter before grouping. A daily rule may share a code with a meal rule.
            daily_failed = {r.key: bits & meal_pass for r, bits in by_rule if bits & meal_pass}
            for keys, mask in _partition(daily_failed).items():
                # All endings in this mask have the same prefix and fail exactly these rules.
                endings = [amounts[id(last[pos])] for pos in _positions(mask)]
                bounds = []
                for key in keys:
                    code = daily_codes[key]
                    parts = [row[code] for row in endings]
                    bounds.append((key, sums[code] + min(parts), sums[code] + max(parts)))
                counts.daily_group(tuple(bounds), len(endings))
        if by_code:
            for codes, mask in _partition(by_code).items():
                counts.groups[codes] += mask.bit_count()
                # Only split same-nutrient overlaps. A mixed failure is already
                # counted in its own group and cannot explain either side alone.
                overlap = mask & multiple
                if len(codes) == 1 and overlap:
                    failed = {r.key: bits & overlap for r, bits in by_rule if bits & overlap}
                    for keys, endings in _partition(failed).items():
                        counts.overlaps[keys] += endings.bit_count()
        for rule, rejected in by_rule:
            only = rejected & ~multiple
            if not only:
                continue
            if rule.meal is not None and rule.meal < len(slots):
                value = amounts[id(prefix[rule.meal - 1])][rule.code]
            else:
                closest = min if rule.sign.startswith("<") else max
                value = closest(amounts[id(last[i])][rule.code] for i in _positions(only))
                if rule.meal is None:
                    value = sums[rule.code] + value
            counts.single(rule, value, only.bit_count())
        for i in _positions(allowed):
            yield (*prefix, last[i])


def _rule_meals(analyzed, intervals, control):
    """Keep only rule inputs for repeated day sums, preserving original entries."""
    required = {interval.code for interval in intervals}
    definitions = {}
    projected = {}
    for key, meal in analyzed.items():
        control.check()
        for nutrient in meal.nutrients:
            definition = nutrient.name, nutrient.unit
            if definitions.setdefault(nutrient.code, definition) != definition:
                # Even an unrequested nutrient can raise a cross-meal error.
                # Leave that decision to combine_meals for each actual day.
                return analyzed
        selected = tuple(n for n in meal.nutrients if n.code in required)
        projected[key] = (meal if len(selected) == len(meal.nutrients)
                          else replace(meal, nutrients=selected))
    return projected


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

    matches, counts = [], _Rejections()
    incomplete = 0
    analyzed = {}
    for slot in slots:
        for entry in slot:
            control.check()
            analyzed[id(entry)] = analyze(entry.lines)
    if indexed and count > len(analyzed):
        analyzed = _rule_meals(analyzed, intervals, control)
    candidates = (_screen(slots, analyzed, intervals, rules, counts, control)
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
                counts.failures[f"eksik:{interval.meal or 'gün'}:{interval.code}"] += 1
            else:
                values[interval.code, interval.meal] = value
        if missing:
            incomplete += 1
            continue
        if not all(i.accepts(values[i.code, i.meal]) for i in intervals):
            failed = [r for r in rules if not OPERATORS[r.sign](values[r.code, r.meal], r.limit)]
            counts.failures.update(r.key for r in failed)
            codes = tuple(sorted({r.code for r in failed}))
            counts.groups[codes] += 1
            if all(r.meal is None for r in failed):
                counts.daily_group(tuple(sorted((r.key, values[r.code, None], values[r.code, None])
                                                for r in failed)))
            if len(failed) == 1:
                rule, = failed
                counts.single(rule, values[rule.code, rule.meal])
            elif len(codes) == 1:
                counts.overlaps[tuple(sorted(r.key for r in failed))] += 1
            continue
        # Recheck the original constraints without relying on merged endpoints.
        if any(not OPERATORS[r.sign](values[r.code, r.meal], r.limit) for r in rules):
            raise ValueError("Birleşik ve özgün kurallar uyuşmuyor.")
        if len(matches) >= MAX_TRIALS:
            raise ValueError("Uygun aday sınırı aşıldı. Aramayı daralt.")
        matches.append(entries)
    control.check()
    violations = count - incomplete - len(matches)
    if sum(counts.groups.values()) != violations:
        raise ValueError("Elenen birleşim sayısı doğrulanamadı.")
    return SearchResult(count, tuple(matches), incomplete, violations,
                        tuple(sorted(counts.failures.items())), tuple(sorted(counts.groups.items())),
                        tuple(counts.singles[k] for k in sorted(counts.singles)),
                        tuple(_option_counts(slots, analyzed, intervals, matches, control)),
                        tuple(sorted(counts.overlaps.items())), tuple(counts.daily[k] for k in sorted(counts.daily)))
