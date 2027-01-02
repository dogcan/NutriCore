"""Seven-day teaching exercise over the daily preview shortlists."""
from collections import Counter
from dataclasses import dataclass, replace
from datetime import date, timedelta
from itertools import combinations, permutations, product

from app.clinical.menu_sodium import SodiumExercise
from app.engine.menu_search import UNLIMITED
from app.engine.menu_shopping import ingredients
from app.services.menu_daily import DailyPreview, UNITS, simulate_day
from app.services.menu_preview import DISPLAY_LIMIT, Request


@dataclass(frozen=True)
class DayInput:
    day: date
    request: Request
    exercise: SodiumExercise


@dataclass(frozen=True)
class Selection:
    day: date
    preview: DailyPreview
    index: int
    exercise: SodiumExercise

    @property
    def candidate(self):
        return self.preview.sodium.menu.candidates[self.index]


def _food(line):
    return ("food", line.item.fdc) if line.item.fdc else ("recipe", line.item.recipe_id)


def _signature(candidate):
    return tuple(frozenset(map(_food, e.lines)) for e in candidate.entries)


def check_repeat_limit(limit):
    if type(limit) is not int or not 1 <= limit <= 4:
        raise ValueError("Haftalık tekrar üst sınırı 1 ile 4 arasında bir tam sayı olmalı.")


def _valid_mains(keys, limit):
    return (all(a != b for a, b in zip(keys, keys[1:]))
            and max(Counter(keys).values()) <= limit)


@dataclass
class ReplacementBlock:
    position: int
    used: int | None
    adjacent: tuple[int, ...]
    limit: tuple[int, ...]
    count: int = 1
    exchange: str | None = None


@dataclass(frozen=True)
class ContentSwap:
    position: int
    other: int
    other_position: int


def _content_swaps(pools, order, day, main, blocks, held, max_repeats, control):
    """Match content in both directions. Each date supplies its own ranked portions."""
    current = _signature(pools[day][order[day]])
    mains = [_food(pool[i].entries[main].lines[0]) for pool, i in zip(pools, order, strict=True)]
    swaps = []
    for block in blocks:
        other = block.used
        if other is None:
            continue
        if other in held:
            block.exchange = "held"
            continue
        block.exchange = "missing"
        for i, candidate in enumerate(pools[other]):
            control.check()
            if _signature(candidate) != current:
                continue
            # The seven signatures are preserved, but the first line of a
            # content can differ across dates. Validate both new first lines.
            trial = mains.copy()
            trial[day] = _food(pools[day][block.position].entries[main].lines[0])
            trial[other] = _food(candidate.entries[main].lines[0])
            if _valid_mains(trial, max_repeats):
                block.exchange = "available"
                swaps.append(ContentSwap(block.position, other, i))
            else:
                block.exchange = "repeat"
            break  # The daily pool is unique by content.
    return swaps


def replacement_review(pools, order, day, main, *, max_repeats, control=UNLIMITED, held=frozenset(),
                       allow_swaps=False):
    """Classify a validated week. Keep first-failure counts and all overlapping blockers."""
    control.check()
    check_repeat_limit(max_repeats)
    if type(day) is not int or not 0 <= day < 7:
        raise ValueError("Haftadan bir gün seç.")
    other = {d: pool[i] for d, (pool, i) in enumerate(zip(pools, order, strict=True)) if d != day}
    used = {_signature(c): d for d, c in other.items()}
    occurrences = {}
    for d, candidate in other.items():
        key = _food(candidate.entries[main].lines[0])
        occurrences.setdefault(key, []).append(d)
    reasons = dict(used=0, adjacent=0, limit=0, available=0)
    positions = []
    blocks = {}
    for i, candidate in enumerate(pools[day]):
        control.check()
        if i == order[day]:
            continue
        key = _food(candidate.entries[main].lines[0])
        duplicate = used.get(_signature(candidate))
        dates = occurrences.get(key, ())
        adjacent = tuple(d for d in dates if abs(day - d) == 1)
        limit = tuple(dates) if len(dates) >= max_repeats else ()
        if duplicate is None and not adjacent and not limit:
            reasons["available"] += 1
            if len(positions) < DISPLAY_LIMIT:
                positions.append(i)
            continue
        reason = "used" if duplicate is not None else "adjacent" if adjacent else "limit"
        reasons[reason] += 1
        group = duplicate, key
        if group in blocks:
            blocks[group].count += 1
        else:
            blocks[group] = ReplacementBlock(i, duplicate, adjacent, limit)
    swaps = []
    if allow_swaps and not positions and day not in held:
        swaps = _content_swaps(pools, order, day, main, blocks.values(), held, max_repeats, control)
    return positions, reasons, list(blocks.values()), swaps


def day_replacements(pools, order, day, main, *, max_repeats, control=UNLIMITED):
    """Single-day choices in daily rank order, excluding the current selection."""
    positions, reasons, _, _ = replacement_review(pools, order, day, main, max_repeats=max_repeats, control=control)
    return positions, reasons


class WeekConflict(ValueError):
    """A proven conflict for a subset of calendar positions."""

    def __init__(self, days, kind, message):
        super().__init__(message)
        self.days = days
        self.kind = kind


def _eligible(day, i, held, previous):
    # Pinned dates stay exactly as shown. Every other date must change.
    return held is None or (day in held) == (i == previous[day])


def _spaced(days):
    """Maximum number of non-adjacent positions in calendar order."""
    last, count = -2, 0
    for day in days:
        if day > last + 1:
            last, count = day, count + 1
    return count


def conflict_coverage(conflict, pools, main, *, max_repeats, control, previous=None, held=None):
    """Recount only the affected dates, before the solver's seven-per-key pruning."""
    contents, groups, positions, items = set(), {}, {}, {}
    dates = []
    for day in conflict.days or range(7):
        daily = set()
        for i, candidate in enumerate(pools[day]):
            control.check()
            if not _eligible(day, i, held, previous):
                continue
            line = candidate.entries[main].lines[0]
            key = _food(line)
            signature = _signature(candidate)
            items.setdefault(key, line.item)
            groups.setdefault(key, set()).add(signature)
            positions.setdefault(key, set()).add(day)
            daily.add(signature)
        contents.update(daily)
        dates.append((day, len(daily)))

    rows = []
    for key, signatures in groups.items():
        control.check()
        days = sorted(positions[key])
        bound = min(max_repeats, len(signatures), _spaced(days))
        rows.append((items[key], days, len(signatures), bound))
    # The same content can occur under two different first rows.
    ceiling = min(len(dates), len(contents), sum(row[3] for row in rows))
    return dates, len(contents), rows, ceiling


def _week_conflict(choices, limit, control):
    """Check necessary conditions, smallest date sets first. Only a search proves feasibility."""
    for size in range(1, 8):
        for days in combinations(range(7), size):
            control.check()
            contents, by_main, positions = set(), {}, {}
            rows = ((d, sig, key) for d in days for _, sig, key in choices[d])
            for day, signature, key in rows:
                contents.add(signature)
                by_main.setdefault(key, set()).add(signature)
                dates = positions.setdefault(key, [])
                if not dates or day != dates[-1]:
                    dates.append(day)
                # Each key contributes at least one to both upper bounds.
                if len(contents) >= size and len(by_main) >= size:
                    break
            if not contents:
                return WeekConflict(days, "empty", "Bu tarihte mevcut menü dışında uygun içerik yok.")
            if len(contents) < size:
                return WeekConflict(days, "content", f"{size} farklı içerik gerekli. Bu tarihler için toplam "
                                    f"{len(contents)} farklı içerik var. Gramaj değişikliği tekrarı önlemez.")
            capacity = sum(min(limit, len(group)) for group in by_main.values())
            if capacity < size:
                return WeekConflict(days, "limit", f"Haftalık tekrar üst sınırı {limit} gün. İlk satırdaki "
                                    f"{len(by_main)} farklı seçenekle {size} günün en fazla {capacity} günü karşılanabilir.")
            spaced_capacity = sum(min(limit, len(group), _spaced(positions[key])) for key, group in by_main.items())
            if spaced_capacity < size:
                return WeekConflict(days, "adjacent", "İlk satırda art arda tekrara izin verilmediğinde mevcut seçenekler "
                                    f"ve tekrar sınırıyla {size} günün en fazla {spaced_capacity} günü karşılanabilir.")
    return None


def _reselect(pools, previous, renew, limit, control):
    """Each index refers only to its date. Compare content, even across different rankings."""
    if (not isinstance(previous, list) or len(previous) != 7
            or any(type(i) is not int or not 0 <= i < len(pools[d]) for d, i in enumerate(previous))):
        raise ValueError("Haftalık seçim değişti. Yeniden önizle.")
    chosen = [pools[d][i] for d, i in enumerate(previous)]
    used = {signature for signature, _ in chosen}
    mains = [key for _, key in chosen]
    if len(used) != 7 or not _valid_mains(mains, limit):
        raise ValueError("Haftalık seçim değişti. Yeniden önizle.")
    if renew is None:
        return previous
    if type(renew) is not int or not 0 <= renew < 7:
        raise ValueError("Haftadan bir gün seç.")
    for i, (signature, key) in enumerate(pools[renew]):
        control.check()
        mains[renew] = key
        if signature not in used and _valid_mains(mains, limit):
            return [*previous[:renew], i, *previous[renew+1:]]
    return previous


def shared_week(candidates, main, *, previous=None, renew=None, max_repeats=4, control=UNLIMITED):
    """Seven dates with identical rules and the same ranked, distinct daily pool."""
    control.check()
    check_repeat_limit(max_repeats)
    if type(main) is not int or not candidates or not 0 <= main < len(candidates[0].entries):
        raise ValueError("Tekrarı denetlenecek öğünü seç.")
    mains = [_food(c.entries[main].lines[0]) for c in candidates]

    if previous is not None:
        # In the shared, deduplicated pool each index uniquely identifies content.
        return _reselect([list(enumerate(mains))] * 7, previous, renew, max_repeats, control)

    # At most four occurrences of one main fit in seven non-adjacent slots.
    # Keep the earliest ranks under that cap, then test at most 7! orders.
    chosen, counts = [], Counter()
    for i, key in enumerate(mains):
        control.check()
        if counts[key] < max_repeats:
            chosen.append(i)
            counts[key] += 1
            if len(chosen) == 7:
                break
    if len(chosen) < 7:
        if len(mains) < 7:
            raise WeekConflict((), "content", f"Hafta için 7 farklı içerik gerekli. Bu seçimlerle {len(mains)} içerik var.")
        if len(counts) == 1:
            raise WeekConflict((0, 1), "adjacent", "İlk satırda tek seçenek var. İki gün art arda tekrar kaçınılmaz.")
        raise WeekConflict((), "limit", f"Haftalık tekrar üst sınırı {max_repeats} gün. İlk satırdaki "
                           f"{len(counts)} farklı seçenekle 7 günün en fazla {len(chosen)} günü karşılanabilir.")
    for order in permutations(chosen):
        control.check()
        if _valid_mains([mains[i] for i in order], max_repeats):
            return list(order)
    raise ValueError("Haftalık tekrar koşulu sağlanamadı.")


def dated_week(candidates, main, *, previous=None, renew=None, held=None, max_repeats=4, control=UNLIMITED,
               require_change=False):
    """Solve seven ranked pools. For held dates, require_change reports a conflict instead of a no-op."""
    control.check()
    check_repeat_limit(max_repeats)
    if len(candidates) != 7 or not all(candidates):
        raise ValueError("Her tarih için en az bir uygun aday gerekli.")
    if type(main) is not int or any(not 0 <= main < len(pool[0].entries) for pool in candidates):
        raise ValueError("Tekrarı denetlenecek öğünü seç.")
    pools = []
    for pool in candidates:
        rows = []
        for candidate in pool:
            control.check()
            signature = _signature(candidate)
            key = _food(candidate.entries[main].lines[0])
            rows.append((signature, key))
        pools.append(rows)
    if held is not None:
        if (renew is not None or not isinstance(held, frozenset) or len(held) >= 7
                or any(type(i) is not int or not 0 <= i < 7 for i in held)):
            raise ValueError("Sabit günleri kontrol et. En az bir gün serbest kalmalı.")
        _reselect(pools, previous, None, max_repeats, control)
    elif previous is not None:
        return _reselect(pools, previous, renew, max_repeats, control)

    # Most constrained date first, then calendar order. For a single main only
    # six other days can block distinct signatures from the same ranked pool.
    choices = []
    for day, pool in enumerate(pools):
        seen = Counter()
        rows = []
        for i, (signature, key) in enumerate(pool):
            control.check()
            # Each daily pool already contains one candidate per content.
            if not _eligible(day, i, held, previous):
                continue
            seen[key] += 1
            if seen[key] <= 7:
                rows.append((i, signature, key))
        choices.append(rows)
    conflict = _week_conflict(choices, max_repeats, control)
    order = sorted(range(7), key=lambda d: len(choices[d]))
    selected, mains = [None] * 7, [None] * 7
    used, counts = set(), Counter()

    def assign(depth):
        if depth == 7:
            return True
        day = order[depth]
        for i, signature, key in choices[day]:
            control.check()
            if (signature in used or counts[key] >= max_repeats
                    or (day and mains[day-1] == key) or (day < 6 and mains[day+1] == key)):
                continue
            selected[day], mains[day] = i, key
            used.add(signature)
            counts[key] += 1
            if assign(depth+1):
                return True
            counts[key] -= 1
            used.remove(signature)
            mains[day] = None
        return False

    if conflict or not assign(0):
        if held is not None and not require_change:
            return previous
        if conflict:
            raise conflict
        raise WeekConflict((), "combined", "Tarihe özel hedefler, farklı içerik ve haftalık tekrar koşulları birlikte sağlanamadı.")
    return selected


def _choose(shortlists, *, control=UNLIMITED):
    # Four ordered slots: breakfast, lunch, snack, dinner. First dinner line
    # identifies the main dish. Ignore portion changes when detecting repeats.
    pools = []
    for choices in shortlists:
        pools.append([(i, _signature(c), _food(c.entries[3].lines[0])) for i, c in enumerate(choices)])
    best = None
    for combination in product(*pools):
        control.check()
        indices, signatures, mains = zip(*combination)
        if len(set(signatures)) != len(signatures) or any(a == b for a, b in zip(mains, mains[1:])):
            continue
        snacks = [s[2] for s in signatures]
        score = (sum(a == b for a, b in zip(snacks, snacks[1:])),
                 sum(n*n for n in Counter(mains).values()), sum(indices), indices)
        if best is None or score < best:
            best = score
    control.check()
    if best is None:
        raise ValueError("Günlük önizlemelerde tekrar koşullarını sağlayan bir hafta bulunamadı.")
    return best[-1]


def _previews(days, control):
    if len(days) != 7:
        raise ValueError("Yedi günlük girdi gerekli.")
    first = days[0]
    previews = []
    for offset, item in enumerate(days):
        control.check()
        req = item.request
        if type(item.day) is not date or item.day - first.day != timedelta(days=offset):
            raise ValueError("Günler ardışık ve sıralı olmalı.")
        if (req.client, req.case, req.catalog_version, req.rules_version) != (
                first.request.client, first.request.case, first.request.catalog_version,
                first.request.rules_version):
            raise ValueError("Danışan, vaka, katalog veya kural sürümü değişti.")
        names = ("Kahvaltı", "Öğle", "Ara öğün", "Akşam")
        if len(req.slots) != 4 or any(not slot or any(e.name != name for e in slot)
                                      for slot, name in zip(req.slots, names)):
            raise ValueError("Kahvaltı, öğle, ara öğün ve akşam sırasını doğrula.")
        result = simulate_day(req, item.exercise, day=item.day, required=UNITS, control=control)
        if not result.sodium.menu.candidates:
            raise ValueError(f"{item.day.isoformat()} için günlük aday yok. Haftalık plan oluşturulmadı.")
        previews.append(result)
    return previews


def simulate_week(days, *, control=UNLIMITED):
    """Bind every daily target and sodium declaration to its own date."""
    days = tuple(days)
    previews = _previews(days, control)
    indices = _choose((p.sodium.menu.candidates for p in previews), control=control)
    return tuple(Selection(item.day, p, i, item.exercise)
                 for item, p, i in zip(days, previews, indices, strict=True))


def recheck_week(previous, days, *, control=UNLIMITED):
    """Rebuild the seven shortlists from current inputs, preserving the selected indices."""
    previous, days = tuple(previous), tuple(days)
    if len(previous) != 7 or len(days) != 7:
        raise ValueError("Yedi günlük seçim ve güncel girdi gerekli.")
    for old, item in zip(previous, days):
        if (old.day != item.day or old.exercise != item.exercise
                or type(old.index) is not int or not 0 <= old.index < len(old.preview.sodium.menu.candidates)):
            raise ValueError("Haftalık seçim veya beyan değişti. Yeniden önizle.")
    fresh = []
    for old, current in zip(previous, _previews(days, control)):
        if old.preview != current:
            raise ValueError(f"{old.day.isoformat()} girdileri veya sonuçları değişti. Yeniden önizle.")
        fresh.append(replace(old, preview=current))
    _choose(((s.candidate,) for s in fresh), control=control)
    return tuple(fresh)


def renew_day(previous, days, *, day, control=UNLIMITED):
    """Find a different content for one date, keeping all other days locked."""
    week = recheck_week(previous, days, control=control)
    if type(day) is not date or day not in {s.day for s in week}:
        raise ValueError("Yenilenecek tarih seçili haftada olmalı.")
    offset = (day - week[0].day).days
    selected = week[offset]
    signature = _signature(selected.candidate)
    choices = tuple(c for c in selected.preview.sodium.menu.candidates if _signature(c) != signature)
    pools = [(s.candidate,) for s in week]
    pools[offset] = choices
    try:
        choice = choices[_choose(pools, control=control)[offset]]
    except ValueError as exc:
        raise ValueError(f"{day.isoformat()} için kısa listede diğer altı güne uyan farklı içerik yok.") from exc
    updated = replace(selected, index=selected.preview.sodium.menu.candidates.index(choice))
    return (*week[:offset], updated, *week[offset+1:])


def shopping_list(previous, days, *, bases=(), control=UNLIMITED):
    """Include only selected lines. Outside salt declarations are not menu items."""
    week = recheck_week(previous, days, control=control)
    result = ingredients(((s.day, s.candidate.entries) for s in week), bases=bases)
    control.check()
    return result
