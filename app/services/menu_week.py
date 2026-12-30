"""Seven-day teaching exercise over the daily preview shortlists."""
from collections import Counter
from dataclasses import dataclass, replace
from datetime import date, timedelta
from itertools import product

from app.clinical.menu_sodium import SodiumExercise
from app.engine.menu_search import UNLIMITED
from app.engine.menu_shopping import ingredients
from app.services.menu_daily import DailyPreview, UNITS, simulate_day
from app.services.menu_preview import Request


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
