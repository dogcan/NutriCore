from concurrent.futures import CancelledError
from dataclasses import replace
from decimal import Decimal as D, localcontext
from fractions import Fraction

import pytest

from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.menu_search import Rule, SearchControl
from app.engine.nutrient_totals import total
from app.engine.targets import Target
from app.services.menu_preview import Request, confirm, content_comparison, preview, ranked_pool, ranking_reason


def option(code, value, grams=100, extra=None):
    nutrients = (Nutrient("x", "X", "u", total([D(value)])),
                 Nutrient("y", "Y", "v", total([None if extra is None else D(extra)])))
    item = Item(code, D(100), nutrients, fdc=code, source="v1")
    return Entry("Test", "08:00", (Line(item, D(grams)),))


def request(*options):
    return Request("client", "case", "catalog", "rules", (options,),
                   (Rule("min", "x", "u", ">=", D(0)),),
                   frozenset((e.lines[0].item.fdc, "v1") for e in options), frozenset(),
                   (Target("x", "u", D(5), D(6)),))


def test_distinct_menus_keep_best_portion_and_limit_to_three():
    req = request(option("d", 12), option("a", 3), option("c", 7),
                  option("a", 3, 200), option("b", 4))
    result = preview(req)
    assert (result.checked, result.distinct) == (5, 4)
    summary, = result.meal_options
    assert (summary.counts.usable, summary.distinct) == (5, 4)
    assert [c.entries[0].lines[0].item.fdc for c in result.candidates] == ["a", "b", "c"]
    assert [c.distances for c in result.candidates] == [(0,), (1,), (1,)]
    assert result.candidates[0].entries[0].lines[0].quantity == 200
    assert confirm(result, req, 1, confirmed=True) == req.slots[0][4:5]


def test_carb_overlap_summary_limits_detail_but_preserves_all_counts():
    from app.services.menu_review import carb_overlaps

    def meal(index, code, value):
        nutrient = Nutrient("carb_total", "KH", "g", total([D(value)]))
        item = Item(code, D(100), (nutrient,), fdc=code, source="v1")
        return Entry(str(index), f"{index+8:02}:00", (Line(item, D(100)),))

    slots = tuple(tuple(meal(i, code, int(code == "a")) for code in ("abc" if i == 4 else "ab"))
                  for i in range(1, 5))
    bounds = tuple(Rule(str(i), "carb_total", "g", ">=", D(1), i) for i in range(1, 5))
    req = Request("client", "case", "catalog", "rules", slots, bounds,
                  frozenset((code, "v1") for code in "abc"), frozenset())
    result = preview(req)
    summary = carb_overlaps(result)
    # Seven sets including meal 4 have two combinations each. Four sets
    # without meal 4 have one each. The editor shows the five largest sets.
    assert len(result.rule_overlaps) == 11
    assert [group["count"] for group in summary["groups"]] == [2] * 5
    assert summary["remaining"] == 8
    assert all(group["bounds"][-1]["meal"] == 4 for group in summary["groups"])


def test_empty_search_caps_examples_without_losing_options_or_days():
    from app.services.menu_limits import failed_options

    # Seven different subsets of missed minima. The first subset occurs twice.
    options = []
    for i, mask in enumerate([1, 2, 3, 4, 5, 6, 7, 1]):
        nutrients = tuple(Nutrient(code, code, "g", total([D(0 if mask & bit else 1)]))
                          for code, bit in (("protein", 1), ("carb_total", 2), ("fat", 4)))
        item = Item(str(i), D(100), nutrients, fdc=str(i), source="v1")
        options.append(Entry("Test", "08:00", (Line(item, D(100)),)))
    for meal in (None, 1):
        rules = tuple(Rule(n.code, n.code, n.unit, ">=", D(1), meal) for n in nutrients)
        result = preview(replace(request(*options), rules=rules, targets=()))
        assert not result.candidates
        report = failed_options(result, set(), {}, {}, SearchControl())["elimination"]
        if meal:
            assert (report["mealRejected"], report["dailyRejected"]) == (8, 0)
            row, = report["meals"]
            assert [g["count"] for g in row["groups"]] == [2, 1, 1]
            assert row["remaining"] == 4
        else:
            assert (report["mealRejected"], report["dailyRejected"]) == (0, 8)
            assert [g["count"] for g in report["dailyGroups"]] == [2, 1, 1, 1, 1]
            assert report["remaining"] == 2
            assert all(b["low"] == b["high"] == "0" for g in report["dailyGroups"] for b in g["bounds"])
        with pytest.raises(CancelledError):
            failed_options(result, set(), {}, {}, SearchControl(cancelled=lambda: True))


def variety_request(first, second, **kwargs):
    req = request(*(option(code, 3) for code in sorted(set(first+second))))
    items = {e.lines[0].item.fdc: e for e in req.slots[0]}
    slots = (tuple(items[c] for c in first),
             tuple(replace(items[c], name="Second", at="12:00") for c in second))
    return replace(req, diversify=True, slots=slots, **kwargs)


def contents(result):
    return ["".join(e.lines[0].item.fdc for e in c.entries) for c in result.candidates]


def test_ranking_reason_uses_exact_distances_then_preferences_repeats_and_ties():
    req = variety_request("ab", "ab", preferred=frozenset({("a", "v1")}), preferred_meals=(("a", 2),))
    first, second, third = preview(req).candidates
    assert ranking_reason(first, second, req) == {"kind": "preferredRepeats"}
    assert ranking_reason(first, third, req) == {"kind": "matches"}
    req = variety_request("ab", "ab")
    first, second, third = preview(req).candidates
    assert ranking_reason(first, second, req) == {"kind": "tie"}
    assert ranking_reason(first, third, req) == {"kind": "repeats"}
    close = replace(second, distances=(Fraction(1, 10**24),))
    assert ranking_reason(first, close, req) == {"kind": "target", "code": "x"}


def test_daily_variety_preserves_full_pool_and_breaks_ties_across_all_prior_choices():
    req = variety_request("ba", "dc")
    assert contents(preview(replace(req, diversify=False))) == ["ac", "ad", "bc"]
    assert contents(ranked_pool(req)) == ["ac", "bd", "ad", "bc"]
    assert contents(preview(variety_request("abc", "def"))) == ["ad", "be", "cf"]
    assert contents(preview(variety_request("cba", "fed"))) == ["ad", "be", "cf"]
    assert contents(preview(variety_request("ab", "ab"))) == ["ab", "ba", "aa"]


def test_variety_never_overrides_preferences_targets_or_review():
    req = variety_request("ab", "ac", preferred=frozenset({("a", "v1")}))
    result = preview(req)
    assert contents(result) == ["ac", "ba", "aa"]
    assert confirm(result, req, 1, confirmed=True) == result.candidates[1].entries
    with pytest.raises(ValueError, match="değişti"):
        confirm(result, replace(req, diversify=False), 1, confirmed=True)
    req = variety_request("ab", "ab", preferred=frozenset({("b", "v1")}),
                          targets=(Target("x", "u", D(6), D(6)),))
    req = replace(req, slots=tuple((slot[0], replace(slot[1], lines=option("b", 4).lines))
                                   for slot in req.slots))
    assert contents(preview(req)) == ["aa", "ab", "ba"]
    assert contents(preview(replace(req, rules=(Rule("max", "x", "u", "<=", D(6)),)))) == ["aa"]


def test_meal_preference_counts_only_the_chosen_slot_and_preserves_target_priority():
    req = variety_request("ab", "ab", preferred=frozenset({("a", "v1")}), preferred_meals=(("a", 2),))
    assert contents(ranked_pool(req)) == ["ba", "aa", "ab", "bb"]
    assert contents(preview(replace(req, preferred_meals=(("a", 1),)))) == ["ab", "aa", "ba"]
    # A single matching meal ranks above two occurrences even without daily diversification.
    assert contents(ranked_pool(replace(req, diversify=False))) == ["ba", "aa", "ab", "bb"]
    closer = replace(req, slots=(req.slots[0], (req.slots[1][0], replace(req.slots[1][1],
                     lines=option("b", 1).lines))), targets=(Target("x", "u", D(4), D(4)),))
    assert contents(preview(closer)) == ["ab", "bb", "ba"]
    with pytest.raises(ValueError, match="değişti"):
        confirm(preview(req), replace(req, preferred_meals=()), 0, confirmed=True)
    for invalid in ((("b", 1),), (("a", True),), (("a", 3),), (("a", 1), ("a", 2))):
        with pytest.raises(ValueError, match="öğün"):
            replace(req, preferred_meals=invalid)


def test_variety_counts_split_portions_once_and_compares_sources_by_meal():
    req = variety_request("a", "a")
    first, = preview(req).candidates
    a, b = (option(code, 3).lines[0] for code in "ab")
    extra = replace(first, entries=(replace(first.entries[0], lines=(b, a, b)), first.entries[1]))
    assert content_comparison(extra, first) == dict(repeats=1, changes=[dict(meal=0, added=[0], removed=[])])
    assert content_comparison(first, extra) == dict(repeats=1, changes=[dict(meal=0, added=[], removed=[0])])
    moved = replace(extra, entries=(replace(extra.entries[0], lines=(a, replace(b, quantity=D(30)))), extra.entries[1]))
    assert content_comparison(moved, extra) == dict(repeats=1, changes=[])


def test_variety_respects_cancellation_inside_a_tie(monkeypatch):
    from app.services import menu_preview

    original = menu_preview._diversify
    started = False

    def interrupt(*args):
        nonlocal started
        started = True
        return original(*args)

    monkeypatch.setattr(menu_preview, "_diversify", interrupt)
    with pytest.raises(CancelledError):
        preview(variety_request("ab", "cd"), control=SearchControl(cancelled=lambda: started))


def test_priority_missing_target_and_true_zero():
    req = request(option("a", 5), option("b", 6, extra=0), option("c", 5, extra=1))
    req = replace(req, targets=(*req.targets, Target("y", "v", D(0), D(0))))
    result = preview(req)
    assert [c.distances for c in result.candidates] == [(0, 0), (0, 1), (0, None)]


def test_exact_portions_and_independent_meal_scope():
    first = option("a", 1)
    line, = first.lines
    split = Line(replace(line.item, servings=3), D("0.5"), "porsiyon")
    req = request(first, option("b", 2, 25))
    req = replace(req, slots=((replace(first, lines=(split,)),), (req.slots[0][1],)),
                  rules=(*req.rules, Rule("slot", "x", "u", "<", D("0.2"), 1)))
    candidate, = preview(req).candidates
    assert candidate.amounts == (Fraction(2, 3), Fraction(1, 6))
    assert candidate.distances == (Fraction(13, 3),)


def test_independent_check_rejects_rounded_false_positive():
    req = request(option("a", 1))
    entry, = req.slots[0]
    line, = entry.lines
    split = Line(replace(line.item, servings=3), D(1), "porsiyon")
    req = replace(req, slots=((replace(entry, lines=(split,)),),),
                  rules=(Rule("upper", "x", "u", "<=", D("0.333")),))
    with localcontext() as context:
        context.prec = 3
        with pytest.raises(ValueError, match="Bağımsız.*upper"):
            preview(req)


def test_empty_pool_explains_source_and_never_suggests_excluded_option():
    req = request(option("a", 5), option("b", 4))
    req = replace(req, allowed=frozenset(), excluded=frozenset({("a", "v1")}))
    result = preview(req)
    assert [r.reason for r in result.rejected] == ["excluded", "unknown"]
    assert result.checked == 0 and not result.candidates
    with pytest.raises(ValueError):
        confirm(result, req, 0, confirmed=True)


def test_cancellation_in_last_verification_prevents_confirmation(monkeypatch):
    from app.services import menu_preview

    req = request(option("a", 5))
    previous = preview(req)
    original = menu_preview._verify
    cancelled = False

    def interrupted(*args):
        nonlocal cancelled
        result = original(*args)
        cancelled = True
        return result

    monkeypatch.setattr(menu_preview, "_verify", interrupted)
    control = SearchControl(cancelled=lambda: cancelled)
    with pytest.raises(CancelledError):
        confirm(previous, req, 0, confirmed=True, control=control)
    assert previous == preview(req)


@pytest.mark.parametrize("field", ["client", "case", "catalog_version", "rules_version"])
def test_stale_scope_or_version(field):
    req = request(option("a", 1))
    with pytest.raises(ValueError, match="değişti"):
        confirm(preview(req), replace(req, **{field: "changed"}), 0, confirmed=True)
    with pytest.raises(ValueError):
        replace(req, **{field: " "})


def test_confirmation_rechecks_source_data_rules_targets_and_candidate():
    req = request(option("a", 5))
    result = preview(req)
    for current in (request(option("a", 6)), request(option("a", 5, 50)),
                    replace(req, targets=()), replace(req, allowed=frozenset()),
                    replace(req, rules=(replace(req.rules[0], limit=D(1)),))):
        with pytest.raises(ValueError, match="değişti"):
            confirm(result, current, 0, confirmed=True)
    fake = replace(result, candidates=(replace(result.candidates[0], amounts=(Fraction(1),)),))
    with pytest.raises(ValueError, match="doğrulanamadı"):
        confirm(fake, req, 0, confirmed=True)
    for index, approved in ((0, False), (0, 1), (-1, True), (True, True), (1, True)):
        with pytest.raises(ValueError):
            confirm(result, req, index, confirmed=approved)


def test_bad_target_definitions():
    req = request(option("a", 1))
    with pytest.raises(ValueError):
        replace(req, targets=req.targets * 2)
    with pytest.raises(ValueError):
        replace(req, targets=(replace(req.targets[0], unit="v"),))


def test_repeated_meals_cached_only_within_one_preview(monkeypatch):
    from app.engine import menu_search
    from app.services import menu_preview
    from unittest.mock import Mock

    analyze = Mock(wraps=menu_search.analyze)
    exact = Mock(wraps=menu_preview._amount)
    monkeypatch.setattr(menu_search, "analyze", analyze)
    monkeypatch.setattr(menu_preview, "_amount", exact)
    req = request(option("a", 1), option("b", 2))
    req = replace(req, slots=(req.slots[0], (option("c", 3), option("d", 4))),
                  allowed=req.allowed.union({("c", "v1"), ("d", "v1")}))
    result = preview(req)
    assert result.checked == 4
    assert analyze.call_count == exact.call_count == 4
    assert preview(req) == result
    assert analyze.call_count == exact.call_count == 8


@pytest.mark.parametrize("change", ["food", "recipe"])
def test_read_only_catalog_detects_change_even_in_unselected_option(tmp_path, monkeypatch, change):
    from app.database import catalog, recipes
    from app.database.meal import food_item, recipe_item
    from app.database.usda import SOURCE
    from app.services.menu_preview import confirm_catalog, preview_catalog

    monkeypatch.setattr(catalog, "ROOT", tmp_path)
    with catalog.catalog() as db:
        db.execute("INSERT INTO sources VALUES(1,?,?, 'test', NULL)", SOURCE)
        db.execute("INSERT INTO foods VALUES(1,1,'123','Test','raw')")
        db.execute("INSERT INTO food_nutrients VALUES(1,'energy',25,'reported',1,'synthetic')")
        recipes.setup(db)
        recipes.save(db, recipes.Recipe("Test", ((1, D(100)),), D(100), 2))
        food = food_item(db, "123")
        recipe = recipe_item(db, recipes.load(db, 1))
    path = tmp_path / "foods.sqlite3"
    before = path.read_bytes()
    slot = tuple(Entry("Test", "08:00", (Line(item, D(100)),)) for item in (food, recipe))
    req = Request("client", "case", "catalog", "rules", (slot,),
                  (Rule("energy", "energy", "kcal", ">", D(0)),),
                  frozenset({("123", food.source)}), frozenset())
    result = preview_catalog(req)
    assert result.distinct == 2
    assert confirm_catalog(result, req, 0, confirmed=True) == slot[:1]
    assert path.read_bytes() == before
    with catalog.catalog() as db:
        if change == "food":
            db.execute("UPDATE food_nutrients SET amount=26")
        else:
            db.execute("UPDATE recipes SET revision=revision+1")
    for check in (lambda: preview_catalog(req), lambda: confirm_catalog(result, req, 0, confirmed=True)):
        with pytest.raises(ValueError, match="değişti"):
            check()
