from dataclasses import replace
from decimal import Decimal as D
from fractions import Fraction

import pytest

from app.database import catalog
from app.engine.menu_catalog import review
from app.services.menu_builder import Dish, Food, Pattern, build_slots
from prototypes.catalog_menu import generate, patterns, prepare


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    root = tmp_path_factory.mktemp("sr_menu")
    return root, *prepare(root)


def test_catalog_combinations_measures_and_exclusions(dataset):
    root, recipe, allowed = dataset
    slots = build_slots(patterns(recipe), root=root)
    assert tuple(map(len, slots)) == (16, 8, 24)
    assert {e.lines[0].grams for e in slots[0]} == {50, 100}
    assert {e.lines[1].grams for e in slots[0]} == {32, 64}
    assert {e.lines[0].grams for e in slots[1]} == {275, D("412.5")}
    assert all(e.lines[0].item.recipe_revision == 1 for e in slots[1])
    salt = {key for key in allowed if key[0] == "173468"}
    checked = review(slots, allowed=allowed-salt, excluded=salt)
    assert not checked.slots[1] and len(checked.rejected) == 8
    assert all(r.reason == "excluded" and r.ingredient in salt for r in checked.rejected)


def test_rank_catalog_and_recalculate_from_raw_sql(dataset):
    root, recipe, allowed = dataset
    path = root / "foods.sqlite3"
    before = path.read_bytes()
    result = generate(root, recipe, allowed)
    menu = result.sodium.menu
    assert (menu.checked, menu.distinct, menu.incomplete, menu.violations) == (3072, 6, 0, 0)
    assert len(menu.candidates) == 3
    assert menu.candidates[0].distances[0] < 12
    with catalog.read_catalog(root) as db:
        def amount(fdc, code):
            value, = db.execute("""SELECT n.amount FROM food_nutrients n JOIN foods f ON f.id=n.food_id
                                   WHERE f.external_id=? AND n.nutrient_code=?""", (fdc, code)).fetchone()
            return Fraction(str(value))

        for candidate, rows, sodium in zip(menu.candidates, result.comparisons,
                                           result.sodium.totals_mg, strict=True):
            # Expand soup directly from its stored ingredients and batch servings.
            weights = []
            for entry in candidate.entries:
                for line in entry.lines:
                    if line.item.fdc:
                        weights.append((line.item.fdc, Fraction(line.quantity)))
                    else:
                        for fdc, grams, servings in db.execute("""
                            SELECT f.external_id,i.net_g,r.servings FROM recipe_items i
                            JOIN recipes r ON i.recipe_id=r.id JOIN foods f ON i.food_id=f.id
                            WHERE r.id=?""", (recipe,)):
                            weights.append((fdc, Fraction(grams)*Fraction(line.quantity)/servings))
            for row in rows:
                expected = sum(amount(fdc, row.target.code)*g/100 for fdc, g in weights)
                assert expected == row.nutrient.value.complete_amount
            assert sum(amount(fdc, "na")*g/100 for fdc, g in weights) + 400 == sodium
    assert path.read_bytes() == before


def test_unknown_measure_revision_duplicate_and_empty_catalog(dataset, tmp_path):
    root, recipe, _ = dataset
    with pytest.raises(ValueError, match="USDA"):
        build_slots(patterns(recipe), root=tmp_path)
    assert not list(tmp_path.iterdir())
    breakfast, lunch, _ = patterns(recipe)
    wrong = replace(breakfast.components[0][0], fdc="172688")
    for pattern, reason in (
        (replace(breakfast, components=((wrong,),)), "ölçü"),
        (replace(lunch, components=((Dish(recipe, 2, (D(1),)),),)), "sürümü"),
        (replace(lunch, components=((Food("170287", (D(10), D(10))),),)), "tekrarlı"),
    ):
        with pytest.raises(ValueError, match=reason):
            build_slots((pattern,), root=root)
    with pytest.raises(ValueError, match="boş"):
        prepare(root)


@pytest.mark.parametrize("values", [(), (D("NaN"),), (D(0),), (D("0.00001"),), (True,)])
def test_invalid_portions_before_catalog_read(tmp_path, values):
    with pytest.raises(ValueError, match="Miktar"):
        build_slots((Pattern("Test", "", ((Food("1", values),),)),), root=tmp_path)


def test_oversize_search_stops_before_materializing_slots(tmp_path):
    with pytest.raises(ValueError, match="Birleşim"):
        build_slots(patterns(1) * 2, root=tmp_path)


def test_wide_catalog_keeps_all_targets_and_distinct_alternatives(tmp_path):
    from prototypes.wide_menu import SCENARIOS, expanded, run
    from app.engine.menu_search import Rule, search

    request, exercise = expanded(tmp_path, wide=True)
    assert tuple(map(len, request.slots)) == (16, 32, 384)
    with pytest.raises(ValueError, match="Arama yapılmadı"):
        search(request.slots, (Rule("energy", "energy", "kcal", ">=", D(0)),))
    expected = ((2, 1), (4872, 229), (307, 96), (0, 0))
    for ranges, (passed, distinct) in zip(SCENARIOS, expected, strict=True):
        result = run(request, exercise, ranges)
        menu = result.sodium.menu
        assert (menu.checked, menu.incomplete, menu.violations) == (196608, 0, 196608-passed)
        assert menu.distinct == distinct
        assert len(menu.candidates) == min(3, distinct)
        for rows, mg in zip(result.comparisons, result.sodium.totals_mg, strict=True):
            assert all(row.difference == 0 for row in rows)
            assert mg < 2000


def test_expanded_menu_against_independent_catalog_totals(tmp_path):
    from itertools import product
    from app.services.menu_daily import simulate_day
    from prototypes.turkish_menu import DAY, expanded

    request, exercise = expanded(tmp_path)
    assert tuple(map(len, request.slots)) == (16, 12, 96)
    codes = ("energy", "protein", "carb_total", "fat", "na")
    with catalog.read_catalog(tmp_path) as db:
        values = {(fdc, code): Fraction(str(value)) for fdc, code, value in db.execute("""
            SELECT f.external_id, n.nutrient_code, n.amount
            FROM foods f JOIN food_nutrients n ON f.id=n.food_id
            WHERE n.nutrient_code IN ('energy','protein','carb_total','fat','na')
              AND n.amount IS NOT NULL""")}
        ingredients = {}
        for key, fdc, grams, servings in db.execute("""
                SELECT r.id, f.external_id, i.net_g, r.servings FROM recipes r
                JOIN recipe_items i ON i.recipe_id=r.id JOIN foods f ON f.id=i.food_id"""):
            ingredients.setdefault(key, []).append((fdc, Fraction(grams)/servings))

    def totals(entry):
        parts = []
        for line in entry.lines:
            if line.item.fdc:
                parts.append((line.item.fdc, Fraction(line.quantity)))
            else:
                parts.extend((fdc, g*Fraction(line.quantity)) for fdc, g in ingredients[line.item.recipe_id])
        return tuple(sum(values[fdc, code]*grams/100 for fdc, grams in parts) for code in codes)

    meals = [[totals(entry) for entry in slot] for slot in request.slots]
    passed, exact = 0, []
    for day in product(*meals):
        energy, protein, carbs, fat, sodium = map(sum, zip(*day))
        if 80 <= protein <= 90 and 220 <= carbs <= 225 and 55 <= fat <= 60 and sodium + 400 < 2000:
            passed += 1
            if energy == 1750:
                exact.append((energy, protein, carbs, fat, sodium+400))
    assert (passed, len(exact)) == (164, 2)
    macros = ("protein", "carb_total", "fat")
    for required, expected, distinct in ((macros, passed, 20), ((*macros, "energy"), len(exact), 1)):
        result = simulate_day(request, exercise, day=DAY, required=required)
        menu = result.sodium.menu
        assert (menu.checked, menu.incomplete, menu.violations) == (18432, 0, 18432-expected)
        assert menu.distinct == distinct and len(menu.candidates) == min(3, distinct)
        reported = {r.target.code: r.nutrient.value.complete_amount for r in result.comparisons[0]}
        assert (*(reported[code] for code in codes[:-1]), result.sodium.totals_mg[0]) in exact
