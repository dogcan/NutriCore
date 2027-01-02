"""In-memory previews for small, explicitly reviewed teaching catalogs."""
from copy import deepcopy
from dataclasses import dataclass, replace
from fractions import Fraction

from app.engine.daily import Entry
from app.engine.menu_catalog import Rejection, review
from app.engine.menu_search import (
    UNLIMITED, DailyFailure, FailureGroups, OptionCounts, Rule, RuleGroups, SingleFailure, search,
)
from app.engine.targets import Target


DISPLAY_LIMIT = 3


@dataclass(frozen=True)
class Request:
    client: str
    case: str
    catalog_version: str
    rules_version: str
    slots: tuple[tuple[Entry, ...], ...]
    rules: tuple[Rule, ...]
    allowed: frozenset[tuple[str, str]]
    excluded: frozenset[tuple[str, str]]
    targets: tuple[Target, ...] = ()
    wide: bool = False
    preferred: frozenset[tuple[str, str]] = frozenset()
    diversify: bool = False
    preferred_meals: tuple[tuple[str, int], ...] = ()  # FDC, one-based meal

    def __post_init__(self):
        if not all(isinstance(v, str) and v.strip() for v in
                   (self.client, self.case, self.catalog_version, self.rules_version)):
            raise ValueError("Danışan, vaka, katalog ve kural sürümü gerekli.")
        if len({t.code for t in self.targets}) != len(self.targets):
            raise ValueError("Tekrarlı sıralama hedefi.")
        if not self.preferred <= self.allowed:
            raise ValueError("Tercih edilen kaynak izinli olmalı.")
        codes = {code for code, _ in self.preferred}
        if len(dict(self.preferred_meals)) != len(self.preferred_meals) or any(
                code not in codes or type(meal) is not int or not 1 <= meal <= len(self.slots)
                for code, meal in self.preferred_meals):
            raise ValueError("Tercih edilen besini ve öğün sırasını kontrol et.")
        units = {r.code: r.unit for r in self.rules}
        if any(not t.code.strip() or not t.unit.strip() or units.get(t.code, t.unit) != t.unit
               for t in self.targets):
            raise ValueError("Sıralama hedefinin ögesi veya birimi uyuşmuyor.")


@dataclass(frozen=True)
class Candidate:
    entries: tuple[Entry, ...]
    amounts: tuple[Fraction, ...]  # Original rule order, including meal scopes.
    distances: tuple[Fraction | None, ...]  # Daily target order, in each target's unit.


@dataclass(frozen=True)
class MealSummary:
    counts: OptionCounts
    distinct: int


@dataclass(frozen=True)
class Preview:
    request: Request
    candidates: tuple[Candidate, ...]
    rejected: tuple[Rejection, ...]
    checked: int
    incomplete: int
    violations: int
    failures: tuple[tuple[str, int], ...]
    distinct: int
    failure_groups: FailureGroups = ()
    single_failures: tuple[SingleFailure, ...] = ()
    meal_options: tuple[MealSummary, ...] = ()
    rule_overlaps: RuleGroups = ()
    daily_failures: tuple[DailyFailure, ...] = ()


def _amount(entries, code, unit):
    """Rebuild from raw item bases without Day, Line.grams or Decimal scaling."""
    result = Fraction(0)
    for entry in entries:
        for line in entry.lines:
            item = line.item
            n = next((n for n in item.nutrients if n.code == code), None)
            if n is None or n.value.gaps or n.value.amount is None:
                return None
            if n.unit != unit:
                raise ValueError(f"Birim uyuşmuyor: {code}")
            divisor = item.basis_g if line.unit == "g" else item.servings
            result += Fraction(n.value.amount) * Fraction(line.quantity) / Fraction(divisor)
    return result


def _verify(entries, request, cache):
    # Entries remain alive in the reviewed slots for the entire preview.
    # Keep exact results local to this request, independent of Decimal totals.
    totals = {}

    def exact(code, unit, meal=None):
        key = code, unit, meal
        if key not in totals:
            value = Fraction(0)
            for entry in entries if meal is None else (entries[meal - 1],):
                part = id(entry), code, unit
                if part not in cache:
                    cache[part] = _amount((entry,), code, unit)
                if cache[part] is None:
                    value = None
                    break
                value += cache[part]
            totals[key] = value
        return totals[key]

    amounts = []
    for rule in request.rules:
        amount = exact(rule.code, rule.unit, rule.meal)
        limit = Fraction(rule.limit)
        if amount is None or not {"<": amount < limit, "<=": amount <= limit,
                                  ">": amount > limit, ">=": amount >= limit}[rule.sign]:
            raise ValueError(f"Bağımsız denetim başarısız: {rule.key}")
        amounts.append(amount)
    distances = []
    for target in request.targets:
        value = exact(target.code, target.unit)
        distances.append(None if value is None else
                         max(Fraction(target.low) - value, value - Fraction(target.high), Fraction(0)))
    return Candidate(entries, tuple(amounts), tuple(distances))


def _source(line):
    item = line.item
    return ("food", item.fdc) if item.fdc else ("recipe", item.recipe_id)


def _identity(entries):
    # Within each meal ignore row order, duplicate portions and serving sizes.
    return tuple(tuple(sorted(set(map(_source, entry.lines)))) for entry in entries)


def _rank(candidate):
    # Lexicographic priority avoids adding unlike units or dividing by zero.
    return tuple((d is None, d) for d in candidate.distances)


def preference_summary(candidate, request):
    """Resolve the same source-qualified occurrences for ranking and display."""
    locations = {}
    if not request.preferred:
        return [], locations, 0
    for meal, entry in enumerate(candidate.entries, 1):
        found = set()
        for line in entry.lines:
            item = line.item
            if (item.fdc, item.source) in request.preferred:
                found.add(item.fdc)
            for code, source, _ in item.ingredients:
                if (code, source) in request.preferred:
                    found.add(code)
        for code in found:
            locations.setdefault(code, []).append(meal)
    wanted = dict(request.preferred_meals)
    matched = sorted(code for code, meals in locations.items()
                     if code not in wanted or wanted[code] in meals)
    repeats = sum(len(meals) - 1 for code, meals in locations.items() if code in wanted)
    return matched, locations, repeats


def _repeats(content):
    # Each food or recipe is counted once per meal, regardless of its portions.
    return sum(map(len, content)) - len({item for meal in content for item in meal})


def _priority(candidate, request, content):
    matched, _, repeats = preference_summary(candidate, request)
    return (_rank(candidate), -len(matched), repeats, _repeats(content) if request.diversify else 0)


def ranking_reason(first, candidate, request):
    """First distinguishing criterion against the winner, before display rounding."""
    winner = _priority(first, request, _identity(first.entries))
    other = _priority(candidate, request, _identity(candidate.entries))
    for target, a, b in zip(request.targets, winner[0], other[0], strict=True):
        if a != b:
            return dict(kind="target", code=target.code)
    for kind, a, b in zip(("matches", "preferredRepeats", "repeats"), winner[1:], other[1:], strict=True):
        if a != b:
            return dict(kind=kind)
    return dict(kind="tie")


def content_comparison(candidate, first):
    """Zero-based display positions, one per changed source even for split portions."""
    def positions(entry):
        result = {}
        for i, line in enumerate(entry.lines):
            result.setdefault(_source(line), i)
        return result

    changes = []
    for i, (entry, original) in enumerate(zip(candidate.entries, first.entries, strict=True)):
        before, after = positions(original), positions(entry)
        added = [pos for key, pos in after.items() if key not in before]
        removed = [pos for key, pos in before.items() if key not in after]
        if added or removed:
            changes.append(dict(meal=i, added=added, removed=removed))
    return dict(repeats=_repeats(_identity(candidate.entries)), changes=changes)


def _diversify(ordered, priorities, control):
    """Promote new meal contents only inside exact ties for the displayed places."""
    seen = set()
    for pos in range(min(DISPLAY_LIMIT, len(ordered))):
        priority = priorities[ordered[pos]]
        winner, most_new = pos, -1
        for i in range(pos, len(ordered)):
            control.check()
            content = ordered[i]
            if priorities[content] != priority:
                break
            unseen = sum(pair not in seen for pair in enumerate(content))
            if unseen > most_new:
                winner, most_new = i, unseen
                if unseen == len(content):
                    break
        # Retain the stable identity order for the remaining tied candidates.
        if winner != pos:
            ordered.insert(pos, ordered.pop(winner))
        seen.update(enumerate(ordered[pos]))


def preview(request, *, control=UNLIMITED):
    ranked = ranked_pool(request, control=control)
    return replace(ranked, candidates=ranked.candidates[:DISPLAY_LIMIT])


def ranked_pool(request, *, control=UNLIMITED):
    """One verified candidate per content, before the daily display limit."""
    control.check()
    request = deepcopy(request)
    reviewed = review(request.slots, allowed=request.allowed, excluded=request.excluded)
    control.check()
    if reviewed.rejected and any(not slot for slot in reviewed.slots):
        return Preview(request, (), reviewed.rejected, 0, 0, 0, (), 0)
    result = search(reviewed.slots, request.rules, wide=request.wide, control=control)
    best, cache = {}, {}
    for entries in result.matches:
        control.check()
        candidate = _verify(entries, request, cache)
        key = _identity(entries)
        if key not in best or _rank(candidate) < _rank(best[key]):
            best[key] = candidate
    priorities = {}
    for key, candidate in best.items():
        control.check()
        priorities[key] = _priority(candidate, request, key)
    ordered = sorted(best, key=lambda key: (priorities[key], key))
    if request.diversify:
        _diversify(ordered, priorities, control)
    # Count content identities across the whole verified pool before preview() takes three.
    summaries = tuple(MealSummary(counts, len({key[i] for key in ordered}))
                      for i, counts in enumerate(result.meal_options))
    control.check()
    return Preview(request, tuple(best[k] for k in ordered), reviewed.rejected,
                   result.checked, result.incomplete, result.violations, result.failures, len(best),
                   result.failure_groups, result.single_failures, summaries, result.rule_overlaps,
                   result.daily_failures)


def confirm(previous, current, index, *, confirmed, control=UNLIMITED):
    """Use a fresh trusted request and the server-held preview, never UI totals."""
    if confirmed is not True or type(index) is not int or not 0 <= index < len(previous.candidates):
        raise ValueError("Geçerli bir aday ve açık onay gerekli.")
    if previous.request != current:
        raise ValueError("Girdiler değişti. Yeniden önizle.")
    fresh = preview(current, control=control)
    if fresh != previous:
        raise ValueError("Önizleme doğrulanamadı.")
    control.check()
    return fresh.candidates[index].entries


def _check_catalog(request, control):
    """Check every candidate source against one read-only SQLite snapshot."""
    from app.database.catalog import read_catalog
    from app.database.meal import refreshed_line

    control.check()
    with read_catalog() as db:
        db.execute("BEGIN")
        items = {}
        for slot in request.slots:
            for entry in slot:
                control.check()
                for line in entry.lines:
                    item = line.item
                    key = (item.fdc, item.recipe_id)
                    if key not in items:
                        items[key] = refreshed_line(db, line).item
                    if items[key] != item:
                        raise ValueError("Besin veya tarif değişti. Seçenekleri yeniden yükle.")


def preview_catalog(request, *, control=UNLIMITED):
    _check_catalog(request, control)
    return preview(request, control=control)


def confirm_catalog(previous, current, index, *, confirmed, control=UNLIMITED):
    entries = confirm(previous, current, index, confirmed=confirmed, control=control)
    _check_catalog(current, control)
    control.check()
    return entries
