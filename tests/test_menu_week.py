from concurrent.futures import CancelledError
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction

import pytest

from app.database import catalog, usda
from app.engine.menu_search import SearchControl
from app.services.menu_week import _choose, renew_day, shopping_list, simulate_week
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


@pytest.fixture(scope="module")
def selected(sample):
    return simulate_week(sample[2])


def test_renew_one_day_rechecks_both_neighbours_and_preserves_the_rest(sample, selected):
    days = sample[2]
    original = tuple(s.index for s in selected)
    assert original == (0, 1, 0, 1, 2, 0, 2)
    with pytest.raises(ValueError, match="kısa listede"):
        renew_day(selected, days, day=days[2].day)
    renewed = renew_day(selected, days, day=days[5].day)
    assert renewed[:5] == selected[:5] and renewed[6] == selected[6]
    assert renewed[5].index == 2
    assert tuple(s.index for s in selected) == original


def test_renewed_week_ingredients_match_manual_batch_calculation(sample, selected):
    days = sample[2]
    renewed = renew_day(selected, days, day=days[-1].day)
    assert renewed[:-1] == selected[:-1] and renewed[-1].index == 1
    rows = {r.fdc: r for r in shopping_list(renewed, days)}
    assert len(rows) == 20
    # 9.5 soup servings, six per batch, plus nine cacık servings.
    assert rows["172420"].net_g == 200 * Fraction(19, 12)
    assert rows["173468"].net_g == 5 * Fraction(19, 12)  # No outside salt.
    assert rows["174158"].net_g == 1500 * Fraction(19, 12) + 48 * 9
    assert rows["171413"].net_g == 20 * Fraction(19, 12) + 165
    assert rows["173904"].net_g == 390
    assert rows["168878"].net_g == 3610 and rows["168878"].raw_g is None
    assert all(r.packages is None for r in rows.values())
    assert [(c.day, c.meal, c.line, c.recipe_id, c.revision)
            for c in rows["172420"].contributions] == [(d.day, "Öğle", 1, 1, 1) for d in days]


def test_recheck_rejects_stale_day_inputs_and_bad_indices(sample, selected):
    days = sample[2]
    first, *rest = days
    for changed in (replace(first, exercise=replace(first.exercise, age=first.exercise.age+1)),
                    replace(first, request=replace(first.request, rules_version="changed"))):
        with pytest.raises(ValueError, match="değişti"):
            renew_day(selected, (changed, *rest), day=days[-1].day)
    for index in (-1, True, 3):
        with pytest.raises(ValueError, match="seçim"):
            shopping_list((replace(selected[0], index=index), *selected[1:]), days)
    with pytest.raises(ValueError, match="Yedi"):
        shopping_list(selected[:-1], days)
    with pytest.raises(ValueError, match="tekrar"):
        shopping_list((replace(selected[0], index=1), *selected[1:]), days)


def test_renewal_and_shopping_share_one_deadline_across_days(sample, selected, monkeypatch):
    from app.engine import menu_search
    from app.services import menu_week

    days = sample[2]
    original = menu_week.simulate_day
    finished = []

    def observed(*args, **kwargs):
        result = original(*args, **kwargs)
        finished.append(kwargs["day"])
        return result

    monkeypatch.setattr(menu_week, "simulate_day", observed)
    monkeypatch.setattr(menu_search, "monotonic", lambda: len(finished))
    with pytest.raises(TimeoutError):
        renew_day(selected, days, day=days[-1].day, control=SearchControl(deadline=1))
    assert finished == [days[0].day]
    with pytest.raises(CancelledError):
        shopping_list(selected, days, control=SearchControl(cancelled=lambda: True))
    assert finished == [days[0].day]


def test_demo_traces_ingredients_and_never_prints_partial_results(sample, monkeypatch, capsys, tmp_path):
    from prototypes import weekly_shopping

    monkeypatch.setattr(weekly_shopping, "four_meals", lambda root: sample[:2])
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    weekly_shopping.main(["--gun", "7", "--izle", "173468"])
    output = capsys.readouterr().out
    assert "2027-01-05 yenilendi" in output and "20 malzeme" in output
    assert "95/12 g" in output and output.count("Tarif 1 v1") == 7
    monkeypatch.setattr(weekly_shopping, "monotonic", lambda: 0)
    monkeypatch.setattr("app.engine.menu_search.monotonic", lambda: 1)
    with pytest.raises(SystemExit) as stopped:
        weekly_shopping.main(["--sure", "1"])
    result = capsys.readouterr()
    assert stopped.value.code == 1 and not result.out and "süre doldu" in result.err
