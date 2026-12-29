"""Seven-day teaching exercise over the daily preview shortlists."""
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import product

from app.clinical.menu_sodium import SodiumExercise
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

    @property
    def candidate(self):
        return self.preview.sodium.menu.candidates[self.index]


def _food(line):
    return ("food", line.item.fdc) if line.item.fdc else ("recipe", line.item.recipe_id)


def _signature(candidate):
    return tuple(frozenset(map(_food, e.lines)) for e in candidate.entries)


def _choose(shortlists):
    # Four ordered slots: breakfast, lunch, snack, dinner. First dinner line
    # identifies the main dish. Ignore portion changes when detecting repeats.
    pools = []
    for choices in shortlists:
        pools.append([(i, _signature(c), _food(c.entries[3].lines[0])) for i, c in enumerate(choices)])
    best = None
    for combination in product(*pools):
        indices, signatures, mains = zip(*combination)
        if len(set(signatures)) != len(signatures) or any(a == b for a, b in zip(mains, mains[1:])):
            continue
        snacks = [s[2] for s in signatures]
        score = (sum(a == b for a, b in zip(snacks, snacks[1:])),
                 sum(n*n for n in Counter(mains).values()), sum(indices), indices)
        if best is None or score < best:
            best = score
    if best is None:
        raise ValueError("Günlük önizlemelerde tekrar koşullarını sağlayan bir hafta bulunamadı.")
    return best[-1]


def simulate_week(days):
    """Bind every daily target and sodium declaration to its own date."""
    days = tuple(days)
    if len(days) != 7:
        raise ValueError("Yedi günlük girdi gerekli.")
    first = days[0]
    previews = []
    for offset, item in enumerate(days):
        req = item.request
        if type(item.day) is not date or item.day != first.day + timedelta(days=offset):
            raise ValueError("Günler ardışık ve sıralı olmalı.")
        if (req.client, req.case, req.catalog_version, req.rules_version) != (
                first.request.client, first.request.case, first.request.catalog_version,
                first.request.rules_version):
            raise ValueError("Danışan, vaka, katalog veya kural sürümü değişti.")
        if len(req.slots) != 4 or any(not slot or slot[0].name != name for slot, name in
                                      zip(req.slots, ("Kahvaltı", "Öğle", "Ara öğün", "Akşam"))):
            raise ValueError("Kahvaltı, öğle, ara öğün ve akşam sırasını doğrula.")
        result = simulate_day(req, item.exercise, day=item.day, required=UNITS)
        if not result.sodium.menu.candidates:
            raise ValueError(f"{item.day.isoformat()} için günlük aday yok. Haftalık plan oluşturulmadı.")
        previews.append(result)
    indices = _choose(p.sodium.menu.candidates for p in previews)
    return tuple(Selection(item.day, p, i) for item, p, i in zip(days, previews, indices, strict=True))
