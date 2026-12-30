from concurrent.futures import CancelledError
from dataclasses import replace
from decimal import Decimal as D
from itertools import permutations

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


def test_index_fallback_for_gaps_and_scoped_rules():
    for slots, rules in ((catalog(True), SIX), (catalog(), (*SIX, rule("meal", "<", 3, 2)))):
        assert search(slots, rules) == search(slots, rules, indexed=False)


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
