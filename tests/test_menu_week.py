from concurrent.futures import CancelledError
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction
from itertools import combinations, combinations_with_replacement, product
from random import Random
from types import SimpleNamespace

import pytest

from app.database import catalog, usda
from app.engine.menu_search import SearchControl
from app.services.menu_week import (
    WeekConflict, _choose, conflict_coverage, dated_week, day_replacements, renew_day, replacement_review,
    shared_week, shopping_list, simulate_week,
)
from prototypes.weekly_menu import SCENARIOS, four_meals, run, schedule


def test_shared_rotation_matches_exhaustive_sequences_and_renewal_respects_neighbours():
    # Each index is a distinct day, even when the first food repeats.
    def candidate(code):
        line = SimpleNamespace(item=SimpleNamespace(fdc=code))
        return SimpleNamespace(entries=[SimpleNamespace(lines=[line])])

    mains = "ABC"
    sequences = [s for s in product(mains, repeat=7) if all(a != b for a, b in zip(s, s[1:]))]
    for size in range(7, 11):
        for codes in combinations_with_replacement(mains, size):
            pool = [candidate(code) for code in codes]
            possible = any(all(s.count(m) <= codes.count(m) for m in mains) for s in sequences)
            if not possible:
                with pytest.raises(ValueError, match="tekrar"):
                    shared_week(pool, 0)
                continue
            week = shared_week(pool, 0)
            assert len(set(week)) == 7 and tuple(codes[i] for i in week) in sequences
            for day in range(7):
                expected = week.copy()
                for i in range(size):
                    trial = week.copy()
                    trial[day] = i
                    if i not in week and tuple(codes[j] for j in trial) in sequences:
                        expected = trial
                        break
                assert shared_week(pool, 0, previous=week, renew=day) == expected
    with pytest.raises(CancelledError):
        shared_week(pool, 0, control=SearchControl(cancelled=lambda: True))


def _dish(key, grams=100):
    lines = [SimpleNamespace(item=SimpleNamespace(fdc=code), grams=grams) for code in key]
    return SimpleNamespace(entries=[SimpleNamespace(lines=lines)])


def test_day_replacements_match_independent_substitution_and_rank_order():
    rng = Random(20270102)
    dishes = [a+b for a in "ABCDE" for b in "12345"]
    for cap in (2, 3, 4):
        for _ in range(10):
            keys = [rng.sample(dishes, 15) for _ in range(7)]
            pools = [[_dish(key, 90+d) for key in row] for d, row in enumerate(keys)]
            order = dated_week(pools, 0, max_repeats=cap)
            current = [pool[i] for pool, i in zip(keys, order, strict=True)]
            for day in range(7):
                expected = []
                for i, key in enumerate(keys[day]):
                    if i == order[day]:
                        continue
                    trial = current.copy()
                    trial[day] = key
                    mains = [k[0] for k in trial]
                    if (len(set(trial)) == 7 and max(mains.count(k) for k in mains) <= cap
                            and all(a != b for a, b in zip(mains, mains[1:]))):
                        expected.append(i)
                positions, counts = day_replacements(pools, order, day, 0, max_repeats=cap)
                assert positions == expected[:3] and counts["available"] == len(expected)
                assert sum(counts.values()) == len(keys[day]) - 1
                auto = dated_week(pools, 0, previous=order, renew=day, max_repeats=cap)
                assert auto[day] == (expected[0] if expected else order[day])


def test_replacement_review_keeps_overlaps_and_groups_first_rows_by_blocking_dates():
    pools = [[_dish(key)] for key in ("A1", "B1", "A2", "C1", "D1", "C2", "E1")]
    pools[1].extend(_dish(key, 60) for key in ("A1", "A3", "A4", "C3", "1C", "E3"))
    positions, counts, blocks, swaps = replacement_review(pools, [0]*7, 1, 0, max_repeats=2, allow_swaps=True)
    assert counts == dict(used=2, adjacent=2, limit=1, available=1)
    assert positions == [6] and not swaps
    assert [(b.position, b.count, b.used, b.adjacent, b.limit) for b in blocks] == [
        (1, 1, 0, (0, 2), (0, 2)), (2, 2, None, (0, 2), (0, 2)),
        (4, 1, None, (), (3, 5)), (5, 1, 3, (), ())]


def test_content_swap_matches_both_daily_pools_and_all_first_rows_by_enumeration():
    rng = Random(721)
    accepted = rejected = 0
    for _ in range(60):
        current = ['A1', 'B2', 'C3', 'A4', 'D5', 'B6', 'E7']
        keys = []
        for d, key in enumerate(current):
            choices = [key]+[k[::-1] if rng.randrange(5)==0 else k for k in current if k!=key and rng.randrange(4)]
            rng.shuffle(choices)
            keys.append(choices)
        pools = [[_dish(k, 70+d) for k in group] for d, group in enumerate(keys)]
        order = [group.index(k) for k, group in zip(current, keys)]
        for day in range(7):
            held = frozenset(d for d in range(7) if d!=day and not rng.randrange(4))
            positions, reasons, blocks, swaps = replacement_review(
                pools, order, day, 0, max_repeats=2, held=held, allow_swaps=True)
            assert not positions and reasons['used'] == len(blocks) == len(keys[day])-1
            expected = []
            for i, new in enumerate(keys[day]):
                for other in range(7):
                    if other == day or other in held or set(new)!=set(current[other]):
                        continue
                    for j, partner in enumerate(keys[other]):
                        if set(partner)!=set(current[day]):
                            continue
                        trial = current.copy()
                        trial[day], trial[other] = new, partner
                        mains = [k[0] for k in trial]
                        if max(mains.count(k) for k in mains) <= 2 and all(a != b for a, b in zip(mains, mains[1:])):
                            expected.append((i, other, j))
                            accepted += 1
                        else:
                            rejected += 1
            assert [(s.position, s.other, s.other_position) for s in swaps] == expected
    assert accepted and rejected


def test_content_swap_checks_cancellation_while_looking_for_reverse_match():
    pools = [[_dish(k)] for k in 'ABCDEFG']
    pools[0].append(_dish('B'))
    pools[1].append(_dish('A'))
    checks = iter([False, False, False, True])
    with pytest.raises(CancelledError):
        replacement_review(pools, [0]*7, 0, 0, max_repeats=1, allow_swaps=True,
                           control=SearchControl(cancelled=lambda: next(checks)))


def test_day_replacements_count_once_ignore_grams_and_do_not_wrap_week():
    pools = [[_dish(key)] for key in ("A1", "B1", "C1", "A2", "D1", "C2", "E1")]
    pools[0].extend(_dish(key, 50) for key in ("1B", "B2", "C3", "E2", "A3"))
    ranks, counts = day_replacements(pools, [0]*7, 0, 0, max_repeats=2)
    assert ranks == [4, 5]
    assert counts == dict(used=1, adjacent=1, limit=1, available=2)
    with pytest.raises(CancelledError):
        day_replacements(pools, [0]*7, 0, 0, max_repeats=2, control=SearchControl(cancelled=lambda: True))


@pytest.mark.parametrize("keys, cap, dates, message", [
    ("A1 B1|C1|A1 B1|D1|A1 B1|E1 F1|G1 H1", 4, (0, 2, 4), "toplam 2 farklı içerik"),
    ("A1|B1|A2|C1|D1|E1|F1", 1, (0, 2), "üst sınırı 1 gün"),
    ("A1|B1|A2|C1|A3|D1|E1", 2, (0, 2, 4), "en fazla 2"),
    ("B1|A1|A2|C1|D1|E1|F1", 4, (1, 2), "art arda"),
    ("A1|A2 B1|B2|C1|D1|E1|F1", 4, (0, 1, 2), "art arda"),
])
def test_conflicts_identify_calendar_positions_and_reason(keys, cap, dates, message):
    pools = [[_dish(k, 10+d) for k in group.split()] for d, group in enumerate(keys.split("|"))]
    with pytest.raises(WeekConflict, match=message) as exc:
        dated_week(pools, 0, max_repeats=cap)
    assert exc.value.days == dates


def test_conflict_check_preserves_nonconsecutive_options_and_date_specific_first_rows():
    # A1 and 1A denote the same daily content with different first lines.
    pools = [[_dish(k)] for k in ("A1", "B1", "A2", "B2", "A3", "B3", "A4")]
    assert dated_week(pools, 0) == [0]*7
    pools[1] = [_dish("1A")]
    with pytest.raises(WeekConflict, match="toplam 1 farklı içerik") as exc:
        dated_week(pools, 0)
    assert exc.value.days == (0, 1)
    _, distinct, rows, bound = conflict_coverage(exc.value, pools, 0, max_repeats=4, control=SearchControl())
    assert len(rows) == 2 and distinct == bound == 1


def test_combined_conflict_does_not_blame_an_unproven_date_or_rule():
    # A1 forces the middle day to B1. Both contents of day three are then taken.
    pools = [[_dish(k) for k in group.split()] for group in
             ("A1", "A2 B1", "A1 B1", "D1", "E1", "F1", "G1")]
    with pytest.raises(WeekConflict, match="birlikte") as exc:
        dated_week(pools, 0)
    assert exc.value.days == ()
    assert exc.value.kind == "combined"
    days, distinct, _, ceiling = conflict_coverage(exc.value, pools, 0, max_repeats=4, control=SearchControl())
    assert len(days) == distinct == ceiling == 7  # Necessary bounds cannot prove a schedule.


def test_conflict_coverage_before_pruning_observes_calendar_gaps_and_cancellation():
    pools = [[_dish(key) for key in ("A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9")],
             [_dish("B1")], [_dish("A2")], [_dish("A3")], [_dish("C1")], [_dish("D1")], [_dish("E1")]]
    with pytest.raises(WeekConflict) as exc:
        dated_week(pools, 0, max_repeats=1)
    assert exc.value.days == (0, 2)
    dates, distinct, rows, ceiling = conflict_coverage(exc.value, pools, 0, max_repeats=1, control=SearchControl())
    assert dates == [(0, 9), (2, 1)] and distinct == 9 and ceiling == 1
    assert len(rows) == 1 and rows[0][1:] == ([0, 2], 9, 1)
    with pytest.raises(CancelledError):
        conflict_coverage(exc.value, pools, 0, max_repeats=1, control=SearchControl(cancelled=lambda: True))


def test_conflict_coverage_counts_only_current_for_fixed_and_only_changes_elsewhere():
    pools = [[_dish(key)] for key in ("A1", "B1", "C1", "D1", "E1", "F1", "G1")]
    pools[0].append(_dish("B2"))
    pools[1].append(_dish("A2"))
    args = dict(previous=[0]*7, held=frozenset(range(1, 7)), max_repeats=4, control=SearchControl())
    with pytest.raises(WeekConflict) as exc:
        dated_week(pools, 0, require_change=True, **args)
    assert exc.value.kind == "adjacent"
    dates, distinct, rows, ceiling = conflict_coverage(exc.value, pools, 0, **args)
    assert dates == [(0, 1), (1, 1)] and distinct == 2 and ceiling == 1
    assert len(rows) == 1 and rows[0][0].fdc == "B"
    assert rows[0][1:] == ([0, 1], 2, 1)


def test_conflict_check_is_cancellable_before_reporting_no_solution(monkeypatch):
    from app.services import menu_week

    pools = [[_dish("A1")] for _ in range(7)]
    check = menu_week._week_conflict
    checking = False

    def started(*args):
        nonlocal checking
        checking = True
        return check(*args)

    monkeypatch.setattr(menu_week, "_week_conflict", started)
    with pytest.raises(CancelledError):
        dated_week(pools, 0, control=SearchControl(cancelled=lambda: checking))


def test_reported_date_sets_are_impossible_by_independent_enumeration():
    rng = Random(2901)
    dishes = [a+b for a in "ABCDE" for b in "123"]
    checked = solved = 0
    for _ in range(300):
        cap = rng.randint(1, 4)
        keys = [rng.sample(dishes, rng.randint(1, 3)) for _ in range(7)]
        pools = [[_dish(k, 10+d) for k in group] for d, group in enumerate(keys)]

        def possible(days):
            for content in product(*(keys[d] for d in days)):
                mains = [dish[0] for dish in content]
                if (len(set(content)) == len(days) and max(mains.count(m) for m in mains) <= cap
                        and all(b-a > 1 or mains[i] != mains[i+1]
                                for i, (a, b) in enumerate(zip(days, days[1:])))):
                    return True
            return False

        try:
            dated_week(pools, 0, max_repeats=cap)
        except WeekConflict as exc:
            assert not possible(exc.days or tuple(range(7)))
            scope = exc.days or tuple(range(7))
            dates, distinct, rows, bound = conflict_coverage(exc, pools, 0, max_repeats=cap, control=SearchControl())
            assert dates == [(d, len(keys[d])) for d in scope]
            contents = {k for d in scope for k in keys[d]}
            assert distinct == len(contents) and {r[0].fdc for r in rows} == {k[0] for k in contents}
            for item, positions, count, limit in rows:
                assert count == sum(k[0] == item.fdc for k in contents)
                assert positions == [d for d in scope if any(k[0] == item.fdc for k in keys[d])]
                spaced = max(n for n in range(1, len(positions)+1)
                             if any(all(b-a > 1 for a, b in zip(group, group[1:]))
                                    for group in combinations(positions, n)))
                assert limit == min(spaced, count, cap)
            assert bound == min(len(scope), distinct, sum(row[3] for row in rows))
            assert (bound < len(scope)) == (exc.kind != "combined")
            checked += bool(exc.days)
        else:
            assert possible(tuple(range(7)))
            solved += 1
    assert checked and solved


def test_dated_week_backtracks_and_compares_content_even_when_ranks_and_portions_change():
    # Starting with A would leave only B for the two following days.
    pools = [[_dish(k, 100+d) for k in keys] for d, keys in enumerate(
        ("AC", "AB", "BA", "D", "E", "F", "G"))]
    order = dated_week(pools, 0, max_repeats=1)
    assert order == [1, 0, 0, 0, 0, 0, 0]
    assert dated_week(pools, 0, previous=order, renew=0) == order
    for broken in ([0]*7, [True, *order[1:]], [1, 2, *order[2:]], order[:-1], "invalid"):
        with pytest.raises(ValueError, match="seçim"):
            dated_week(pools, 0, previous=broken)
    with pytest.raises(CancelledError):
        dated_week(pools, 0, control=SearchControl(cancelled=lambda: True))


@pytest.mark.parametrize("cap", [1, 2, 3, 4])
def test_dated_week_and_renewal_match_exhaustive_small_pools(cap):
    for options in (
        ("A1 B2", "A2 C1", "B2 A3", "C1 B3", "D2 A4", "A3 E1", "D1 A1 F1"),
        ("A1", "A2", "B1", "C1", "D1", "E1", "F1 G1"),
        ("A1 B1", "B1 C1", "D1 C2", "E1", "F1 B2", "A1 G1", "G1 H1"),
    ):
        keys = [s.split() for s in options]
        pools = [[_dish(k, 10+d) for k in choices] for d, choices in enumerate(keys)]
        def valid(order):
            content = [pool[i] for pool, i in zip(keys, order, strict=True)]
            mains = [key[0] for key in content]
            return (len(set(content)) == 7 and all(a != b for a, b in zip(mains, mains[1:]))
                    and max(mains.count(m) for m in mains) <= cap)
        possible = [list(seq) for seq in product(*(range(len(p)) for p in pools)) if valid(seq)]
        if not possible:
            with pytest.raises(ValueError, match="tekrar"):
                dated_week(pools, 0, max_repeats=cap)
            continue
        selected = dated_week(pools, 0, max_repeats=cap)
        assert selected in possible
        for d in range(7):
            expected = next((p for p in possible if p != selected and
                             p[:d] + p[d+1:] == selected[:d] + selected[d+1:]), selected)
            assert dated_week(pools, 0, previous=selected, renew=d, max_repeats=cap) == expected
        for mask in range(127):
            held = frozenset(d for d in range(7) if mask & (1 << d))
            options = [p for p in possible if all((p[d] == selected[d]) == (d in held) for d in range(7))]
            changed = dated_week(pools, 0, previous=selected, held=held, max_repeats=cap)
            assert changed in (options or [selected])
            if len(held) == 6:
                day, = set(range(7)) - held
                assert changed == dated_week(pools, 0, previous=selected, renew=day, max_repeats=cap)
            if options:
                assert dated_week(pools, 0, previous=selected, held=held, max_repeats=cap,
                                  require_change=True) == changed
            else:
                with pytest.raises(WeekConflict):
                    dated_week(pools, 0, previous=selected, held=held, max_repeats=cap, require_change=True)


def test_shared_repeat_limit_applies_to_selection_validation_and_renewal():
    pool = [_dish(key) for key in "A1 B1 A2 C1 B2 D1 C2 A3 E1".split()]
    with pytest.raises(ValueError, match="tekrar"):
        shared_week(pool, 0, max_repeats=1)
    order = shared_week(pool, 0, max_repeats=2)
    assert order == list(range(7))
    assert shared_week(pool, 0, max_repeats=2, previous=order, renew=5)[5] == 8
    with pytest.raises(ValueError, match="seçim"):
        shared_week(pool, 0, max_repeats=2, previous=[0, 1, 2, 3, 4, 7, 6])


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
