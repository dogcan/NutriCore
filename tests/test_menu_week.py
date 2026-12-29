from dataclasses import replace
from decimal import Decimal

import pytest

from app.database import catalog, usda
from app.services.menu_week import _choose, simulate_week
from prototypes.weekly_menu import SCENARIOS, four_meals, run, schedule


@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    root = tmp_path_factory.mktemp("week")
    request, exercise = four_meals(root)
    with catalog.read_catalog(root) as db:
        assert db.execute("SELECT provider,release,license,url FROM sources").fetchall() == [
            (*usda.SOURCE, "CC0 1.0", usda.URL)]
    return request, exercise, tuple(schedule(request, exercise))


def test_daily_snack_and_weekly_rotation(sample):
    request, exercise, days = sample
    result = run(request, exercise, SCENARIOS[-1]).sodium.menu
    assert (result.checked, result.incomplete, result.violations, result.distinct) == (196608, 0, 196458, 44)
    week = simulate_week(days)
    assert [s.day for s in week] == [d.day for d in days]
    seen = set()
    previous = None
    for selected in week:
        entries = selected.candidate.entries
        assert [e.at for e in entries] == ["08:00", "12:30", "16:00", "19:00"]
        signature = tuple(frozenset((r.item.fdc, r.item.recipe_id) for r in e.lines) for e in entries)
        assert signature not in seen
        seen.add(signature)
        main = entries[3].lines[0].item.fdc
        assert main != previous
        previous = main
        rows = selected.preview.comparisons[selected.index]
        assert len(rows) == 4 and all(r.difference == 0 for r in rows)
        assert selected.preview.sodium.totals_mg[selected.index] < 2000


def test_no_week_if_one_day_has_no_candidate(sample):
    _, _, days = sample
    req = days[1].request
    targets = (replace(req.targets[0], low=Decimal(0), high=Decimal(0)), *req.targets[1:])
    invalid = replace(days[1], request=replace(req, targets=targets))
    with pytest.raises(ValueError, match=days[1].day.isoformat()):
        simulate_week((days[0], invalid, *days[2:]))


def test_week_requires_consistent_scope_dates_and_approval(sample):
    _, _, days = sample
    for first in (replace(days[0], request=replace(days[0].request, client="other")),
                  replace(days[0], exercise=replace(days[0].exercise, approved=False)),
                  replace(days[0], day=days[1].day),
                  replace(days[0], request=replace(days[0].request, slots=days[0].request.slots[:3]))):
        with pytest.raises(ValueError):
            simulate_week((first, *days[1:]))
    with pytest.raises(ValueError):
        simulate_week(days[:-1])


def test_repetition_ignores_grams_and_prevents_consecutive_main(sample):
    request, exercise, _ = sample
    candidate = run(request, exercise, SCENARIOS[-1]).sodium.menu.candidates[0]
    dinner = candidate.entries[-1]
    line = replace(dinner.lines[0], quantity=Decimal(80))
    changed = replace(dinner, lines=(line, *dinner.lines[1:]))
    same = replace(candidate, entries=(*candidate.entries[:-1], changed))
    other = replace(candidate, entries=(*candidate.entries[:2], request.slots[2][-1], dinner))
    with pytest.raises(ValueError, match="tekrar"):
        _choose(((candidate,), (other,)))
    alternate = next(e for e in request.slots[-1] if e.lines[0].item.fdc != line.item.fdc)
    different = replace(candidate, entries=(*candidate.entries[:-1], alternate))
    with pytest.raises(ValueError, match="tekrar"):
        _choose(((candidate,), (different,), (same,)))
