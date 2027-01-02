from concurrent.futures import CancelledError
from dataclasses import replace
from decimal import Decimal as D
from itertools import permutations, product

import pytest

from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.menu_catalog import review
from app.engine import menu_search
from app.engine.menu_search import Rule, SearchControl, intersect, search
from app.engine.nutrient_totals import total


def rule(key, sign, limit, meal=None, unit="u"):
    return Rule(key, "x", unit, sign, D(limit), meal)


SIX = (rule("min", ">=", 6), rule("max", "<=", 6))


def catalog(missing=False):
    def nutrient(value):
        return (Nutrient("x", "X", "u", total([value])),)

    food = Item("A", D(100), nutrient(D(1)), fdc="1", source="Synthetic v1")
    recipe = Item("B", D(100), nutrient(None if missing else D(3)),
                  recipe_id=2, recipe_revision=1, source="Synthetic recipe v1",
                  ingredients=(("1", "Synthetic v1", D(300)),))
    return tuple(tuple(Entry(name, at, (Line(item, D(g)),))
                       for item in (food, recipe) for g in (100, 200))
                 for name, at in (("A1", "08:00"), ("A2", "12:00"), ("A3", "18:00")))


def test_reference_catalog_exact_set_and_identity():
    slots = catalog()
    result = search(slots, SIX)
    assert (result.checked, result.incomplete, result.violations) == (64, 0, 57)
    expected = set(permutations((0, 1, 2))) | {(1, 1, 1)}
    assert len(result.matches) == 7
    assert {tuple(slot.index(entry) for slot, entry in zip(slots, candidate, strict=True))
            for candidate in result.matches} == expected
    assert search(slots, reversed(SIX)) == result
    assert sum(dict(result.failures).values()) == 57
    assert result.matches[0][2].lines[0].item.recipe_revision == 1
    assert result.meal_options == (menu_search.OptionCounts(0, 0, 1, 3),) * 3


def test_meal_options_separate_local_rejections_from_unmatched_days():
    slots = catalog(missing=True)
    rules = (*SIX, rule("morning", ">=", 2, 1))
    counts = menu_search.OptionCounts
    result = search(slots, rules)
    assert result.meal_options == (counts(2, 1, 0, 1), counts(2, 0, 1, 1), counts(2, 0, 1, 1))
    assert result == search(slots, reversed(rules), indexed=False)
    # Even with no full day, a locally valid option isn't a meal-bound failure.
    strict = search(slots, (*SIX, rule("morning", ">", 2, 1)))
    assert strict.meal_options == (counts(2, 2, 0, 0), counts(2, 0, 2, 0), counts(2, 0, 2, 0))


def test_meal_options_apply_only_relevant_nutrients_and_scopes():
    first, second, _ = catalog()
    # A nutrient present only in the first meal is not required in the second.
    item = second[0].lines[0].item
    other = replace(item.nutrients[0], code="y", value=total([None]))
    line = replace(second[0].lines[0], item=replace(item, nutrients=(other,)))
    slots = (first, (replace(second[0], lines=(line,)),))
    result = search(slots, (rule("only-first", "<", 3, 1),))
    assert result.meal_options == (menu_search.OptionCounts(0, 2, 0, 2), menu_search.OptionCounts(0, 0, 0, 1))


def test_option_summary_honors_cancellation_before_return(monkeypatch):
    original = menu_search._option_counts
    started = False

    def observe(*args):
        nonlocal started
        started = True
        yield from original(*args)

    monkeypatch.setattr(menu_search, "_option_counts", observe)
    with pytest.raises(CancelledError):
        search(catalog(), SIX, control=SearchControl(cancelled=lambda: started))


def test_lock_meal_and_keep_scopes_separate():
    slots = catalog()
    locked = search((slots[0][:1], *slots[1:]), SIX)
    assert locked.checked == 16 and len(locked.matches) == 2
    scoped = search(slots, (*SIX, rule("breakfast", "<", 2, meal=1)))
    assert scoped.matches == locked.matches
    assert all(entries[0] is slots[0][0] for entries in locked.matches)
    blocked = search((slots[0][-1:], *slots[1:]), SIX)
    assert not blocked.matches and blocked.violations == 16


def test_unknown_recipe_does_not_count_as_zero():
    result = search(catalog(missing=True), SIX)
    assert (result.incomplete, result.violations, len(result.matches)) == (56, 7, 1)
    assert dict(result.failures)["eksik:gün:x"] == 56
    assert all(e.lines[0].grams == 200 for e in result.matches[0])


@pytest.mark.parametrize("low,high", [(">", "<="), (">=", "<"), (">", "<")])
def test_open_endpoints_conflict_with_equal_bound(low, high):
    with pytest.raises(ValueError, match="first.*second"):
        intersect([rule("first", low, 8), rule("second", high, 8)])


def test_tighter_bounds_and_strict_ties():
    rules = [rule("a", ">=", 4), rule("b", "<=", 8), rule("c", ">=", 6),
             rule("d", "<=", 9), rule("e", "<", 8), rule("f", ">", 6)]
    for order in (rules, reversed(rules)):
        merged, = intersect(order)
        assert (merged.lower.key, merged.upper.key) == ("f", "e")
        assert not merged.accepts(D(6)) and not merged.accepts(D(8))
        assert merged.accepts(D("7.999999999999999999"))


@pytest.mark.parametrize("sign,expected", [("<", 0), ("<=", 1), (">", 0), (">=", 1)])
def test_exact_endpoint_without_display_rounding(sign, expected):
    locked = tuple(slot[:1] for slot in catalog())
    result = search(locked, [rule("endpoint", sign, 3)])
    assert len(result.matches) == expected


def test_invalid_rule_and_slot_types():
    with pytest.raises(ValueError):
        search(catalog(), [None])
    with pytest.raises(ValueError):
        search(((None,),), SIX)
    for bad in (True, 0, -1):
        with pytest.raises(ValueError):
            rule("invalid", "<=", 10, bad)


@pytest.mark.parametrize("rules", [(), (SIX[0], SIX[0]), (rule("u", "<", 8, unit="g"),),
                                   (*SIX, rule("u", "<", 8, unit="g")),
                                   (rule("a", "<", 0),), (rule("m", ">", 2, 4),),
                                   (rule("a", ">", 9), rule("b", "<", 8))])
def test_invalid_requests_fail_before_returning_candidates(rules):
    with pytest.raises(ValueError):
        search(catalog(), rules)


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-1"])
def test_invalid_limits(value):
    with pytest.raises(ValueError):
        rule("bad", "<", value)


def test_invalid_catalog_and_search_limit():
    slots = catalog()
    for bad in ((), ((),), ((slots[0][0], slots[1][0]),)):
        with pytest.raises(ValueError):
            search(bad, SIX)
    with pytest.raises(ValueError, match="Arama yapılmadı"):
        search(slots * 3, SIX)


@pytest.mark.parametrize("sign", ["<", "<=", ">", ">="])
def test_index_matches_full_search_with_ties_and_multiple_failures(sign):
    slots = catalog()
    last = slots[-1]
    slots = (*slots[:-1], (last[3], last[0], last[2], last[0], last[1]))
    for boundary in range(1, 20):
        rules = [rule("test", sign, boundary), rule("also", sign, boundary + 1)]
        assert search(slots, rules) == search(slots, rules, indexed=False)


def test_index_preserves_decimal_addition_and_does_not_round_threshold():
    from decimal import localcontext
    slots = catalog()
    entry = slots[-1][0]
    def scaled(q):
        return replace(entry, lines=(replace(entry.lines[0], quantity=D(q)),))
    slots = ((scaled("100"),), (scaled("0.4"), scaled("0.6")))
    with localcontext() as ctx:
        ctx.prec = 3
        rules = [rule("equal", "<=", "1.00")]
        fast = search(slots, rules)
        assert fast == search(slots, rules, indexed=False)
        assert len(fast.matches) == 1


def test_index_matches_full_search_for_gaps_and_scoped_rules():
    for slots, rules in ((catalog(True), SIX), (catalog(), (*SIX, rule("meal", "<", 3, 2)))):
        assert search(slots, rules) == search(slots, rules, indexed=False)


def expanded_catalog(missing=False):
    extra = tuple(Nutrient(f"extra{i}", str(i), "g", total([D(i)])) for i in range(79))

    def extend(entry):
        line, = entry.lines
        local = Nutrient("y", "Y", "g", total([D(1)]))
        item = replace(line.item, nutrients=(*extra, *line.item.nutrients, local))
        return replace(entry, lines=(replace(line, item=item),))

    return tuple(tuple(map(extend, slot)) for slot in catalog(missing))


@pytest.mark.parametrize("missing", [False, True])
def test_only_rule_nutrients_are_summed_per_day_without_changing_results(monkeypatch, missing):
    slots = expanded_catalog(missing)
    rules = (*SIX, Rule("local", "y", "g", ">=", D(2), 2))
    expected = search(slots, rules, indexed=False)
    original = menu_search.combine_meals
    widths = set()

    def check(meals):
        widths.update(tuple(n.code for n in m.nutrients) for m in meals)
        return original(meals)

    monkeypatch.setattr(menu_search, "combine_meals", check)
    result = search(slots, rules)
    assert result == expected
    assert len(result.matches) == (1 if missing else 3)
    assert widths == {("x", "y")}
    assert len(result.matches[0][0].lines[0].item.nutrients) == 81


@pytest.mark.parametrize("indexed", [False, True])
def test_unrequested_nutrient_definition_conflict_still_stops_search(indexed):
    first, second, third = expanded_catalog()
    entry = second[0]
    line, = entry.lines
    extra, *rest = line.item.nutrients
    item = replace(line.item, nutrients=(replace(extra, unit="mg"), *rest))
    changed = replace(entry, lines=(replace(line, item=item),))
    with pytest.raises(ValueError, match="extra0"):
        search((first, (changed,), third), SIX, indexed=indexed)


def test_cancellation_when_preparing_rule_inputs(monkeypatch):
    original = menu_search._rule_meals
    started = False

    def interrupt(*args):
        nonlocal started
        started = True
        return original(*args)

    monkeypatch.setattr(menu_search, "_rule_meals", interrupt)
    with pytest.raises(CancelledError):
        search(expanded_catalog(), SIX, control=SearchControl(cancelled=lambda: started))


@pytest.mark.parametrize("sign", ["<", "<=", ">", ">="])
def test_meal_index_matches_full_scan_for_all_positions_and_exact_ties(sign):
    slots = catalog()
    for length in (1, 2, 3):
        for position in range(1, length + 1):
            scoped = rule("scoped", sign, 2, position)
            for rules in ((scoped,), (*SIX, scoped)):
                assert search(slots[:length], rules) == search(slots[:length], rules, indexed=False)


def test_meal_index_groups_overlapping_rejections_once_before_aggregation(monkeypatch):
    from unittest.mock import Mock

    def entry(name, values):
        nutrients = tuple(Nutrient(code, code, "u", total([D(v)]))
                          for code, v in zip("xyz", values, strict=True))
        return Entry(name, "", (Line(Item(name, D(100), nutrients), D(100)),))

    slots = (tuple(entry("First", (x, 0, 0)) for x in (0, 1)),
             tuple(entry("Last", values) for values in product((0, 1), repeat=3)))
    rules = (rule("day", "<", 1), rule("first", "<", 1, 1), rule("last", "<=", 0, 2),
             Rule("y-last", "y", "u", ">=", D(1), 2), Rule("z-day", "z", "u", ">", D(0)))
    combine = Mock(wraps=menu_search.combine_meals)
    monkeypatch.setattr(menu_search, "combine_meals", combine)
    result = search(slots, rules)
    assert combine.call_count == len(result.matches) == 1
    assert result == search(slots, reversed(rules), indexed=False)
    assert result.violations == 15 and result.incomplete == 0
    assert dict(result.failures) == {"day": 12, "first": 8, "last": 8, "y-last": 8, "z-day": 8}
    assert dict(result.failure_groups) == {
        ("x",): 3, ("y",): 1, ("z",): 1, ("x", "y"): 3, ("x", "z"): 3,
        ("y", "z"): 1, ("x", "y", "z"): 3,
    }
    # Only the three days passing both y and z belong to these x-only groups.
    assert dict(result.rule_overlaps) == {
        ("day", "first"): 1, ("day", "last"): 1, ("day", "first", "last"): 1,
    }
    assert result.daily_failures == (menu_search.DailyFailure(1, (("z-day", D(0), D(0)),)),)


@pytest.mark.parametrize("missing", [False, True])
def test_daily_groups_only_count_complete_days_after_every_meal_passes(missing):
    from collections import defaultdict

    def entry(i, x, y):
        nutrients = (Nutrient("x", "X", "u", total([D(x)])),
                     Nutrient("y", "Y", "u", total([None if y is None else D(y)])))
        return Entry(str(i), "", (Line(Item("A", D(100), nutrients), D(100)),))

    values = (((1, 2), (2, 3), (3, 0)), ((0, 0), (1, None if missing else 1), (2, 4), (3, 5)))
    slots = tuple(tuple(entry(i, *v) for v in options) for i, options in enumerate(values))
    rules = (rule("first", ">=", 2, 1), rule("last", "<", 3, 2),
             rule("min", ">=", 4), Rule("max", "y", "u", "<", D(4)))
    expected = defaultdict(list)
    for (a, b), (c, d) in product(*values):
        if d is None or a < 2 or c >= 3:
            continue
        keys = tuple(k for k, failed in (("max", b + d >= 4), ("min", a + c < 4)) if failed)
        if keys:
            expected[keys].append({"min": a + c, "max": b + d})
    result = search(slots, rules)
    assert result == search(slots, reversed(rules), indexed=False)
    assert result.daily_failures == tuple(
        menu_search.DailyFailure(len(rows), tuple((k, min(r[k] for r in rows), max(r[k] for r in rows))
                                                  for k in keys))
        for keys, rows in sorted(expected.items()))
    assert sum(map(len, expected.values())) + len(result.matches) == 2 * (2 if missing else 3)


def test_missing_data_takes_priority_over_indexed_meal_violations():
    result = search(catalog(True), (rule("first", ">", 20, 1), *SIX))
    assert result.incomplete == 56 and result.violations == 8
    assert result.failure_groups == ((("x",), 8),)
    assert dict(result.failures)["first"] == 8
    # Of the eight complete days, only (2,2,2) satisfies both daily rules.
    assert result.single_failures == (menu_search.SingleFailure(rule("first", ">", 20, 1), 1, D(2)),)
    assert result.rule_overlaps == ((("first", "min"), 7),)


def test_single_violation_ignores_closer_values_failing_another_rule_for_same_nutrient():
    slots = catalog()[:2]
    day = rule("day", "<=", 1)
    rules = (day, rule("first", "<=", 2, 1), rule("last", ">=", 2, 2))
    # The minimum day (1,1) also misses the last-meal bound. Six days satisfy
    # both meal rules, of which (1,2) is the closest to the daily maximum.
    result = search(slots, rules)
    assert result.failure_groups == ((("x",), 16),)
    assert result.single_failures == (menu_search.SingleFailure(day, 6, D(3)),)
    assert dict(result.rule_overlaps) == {
        ("day", "first"): 6, ("day", "last"): 2, ("day", "first", "last"): 2,
    }
    assert result == search(slots, reversed(rules), indexed=False)


@pytest.mark.parametrize("sign,limit,expected", [("<", 1, 1), ("<=", 0, 1), (">", 6, 6), (">=", 7, 6)])
def test_single_failure_keeps_nearest_endpoint_for_first_and_last_meal(sign, limit, expected):
    first, last = catalog()[:2]
    slots = (first, tuple(reversed(last)) + last[:1])
    for position in (1, 2):
        bound = rule("meal", sign, limit, position)
        result = search(slots, (bound,))
        assert result.single_failures == (menu_search.SingleFailure(bound, 20, D(expected)),)
        assert result == search(slots, (bound,), indexed=False)


def test_index_prunes_before_day_aggregation(monkeypatch):
    from unittest.mock import Mock
    combine = Mock(wraps=menu_search.combine_meals)
    monkeypatch.setattr(menu_search, "combine_meals", combine)
    result = search(catalog(), SIX)
    assert combine.call_count == len(result.matches) == 7
    assert result == search(catalog(), SIX, indexed=False)
    assert combine.call_count == 71


def test_wide_limits_never_return_an_incomplete_result(monkeypatch):
    with pytest.raises(ValueError, match="Arama yapılmadı"):
        search(catalog() * 3, SIX, wide=True)
    monkeypatch.setattr(menu_search, "MAX_TRIALS", 5)
    with pytest.raises(ValueError, match="Uygun aday"):
        search(catalog(), SIX, wide=True)


def test_review_traces_excluded_ingredient_and_unknown_source():
    slots = catalog()
    base = ("1", "Synthetic v1")
    extra = ("2", "Synthetic v1")
    entry = slots[0][2]
    line, = entry.lines
    recipe = replace(line.item, ingredients=(*line.item.ingredients, (*extra, D(50))))
    option = replace(entry, lines=(slots[0][0].lines[0], replace(line, item=recipe)))
    choices = ((slots[0][0], option), *slots[1:])
    checked = review(choices, allowed=[base], excluded=[extra])
    problem, = checked.rejected
    assert (problem.meal, problem.option, problem.line) == (1, 2, 2)
    assert (problem.reason, problem.ingredient) == ("excluded", extra)
    assert len(search(checked.slots, SIX).matches) == 2
    changed = review(choices, allowed=[base, ("2", "Synthetic v2")], excluded=[])
    assert changed.rejected[0].reason == "unknown"
    assert review(choices, allowed=[base, extra], excluded=[]).slots == choices
    with pytest.raises(ValueError):
        review(choices, allowed=[base], excluded=[base])


@pytest.mark.parametrize("patch,reason", [
    ({"recipe_revision": None}, "recipe"), ({"ingredients": ()}, "recipe"),
    ({"source": ""}, "source"), ({"fdc": "1"}, "source"),
    ({"ingredients": (("1", "Synthetic v1", D(0)),)}, "quantity"),
])
def test_unverified_recipe_cannot_remove_locked_slot(patch, reason):
    entry = catalog()[0][2]
    line, = entry.lines
    locked = replace(entry, lines=(replace(line, item=replace(line.item, **patch)),))
    checked = review(((locked,),), allowed=[("1", "Synthetic v1")], excluded=[])
    assert checked.rejected[0].reason == reason
    assert checked.slots == ((),)
    with pytest.raises(ValueError, match="seçenek"):
        search(checked.slots, SIX)


def test_cancel_index_when_every_ending_is_rejected(monkeypatch):
    calls = []
    original = menu_search.bisect_left

    def observed(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(menu_search, "bisect_left", observed)
    control = SearchControl(cancelled=lambda: bool(calls))
    rules = (rule("impossible", ">=", 1000),)
    with pytest.raises(CancelledError, match="iptal"):
        search(catalog(), rules, control=control)
    assert len(calls) == 1
    assert search(catalog(), rules).violations == 64


def test_deadline_discards_partial_full_scan_at_exact_boundary(monkeypatch):
    calls = []
    original = menu_search.combine_meals

    def observed(meals):
        calls.append(1)
        return original(meals)

    monkeypatch.setattr(menu_search, "combine_meals", observed)
    monkeypatch.setattr(menu_search, "monotonic", lambda: 10 + len(calls))
    with pytest.raises(TimeoutError, match="süre"):
        search(catalog(), (rule("all", ">=", 0),), indexed=False, control=SearchControl(deadline=12))
    assert len(calls) == 2


def test_invalid_search_controls():
    for deadline in (True, float("nan"), float("inf"), "10"):
        with pytest.raises(ValueError):
            SearchControl(deadline=deadline)
    with pytest.raises(ValueError):
        SearchControl(cancelled=False)
