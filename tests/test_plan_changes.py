from decimal import Decimal

from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.services.plan_changes import changes


def meal(*grams, at="08:00", fdc="123"):
    energy = Nutrient("energy", "Enerji", "kcal", total([Decimal(100)]))
    item = Item(f"Test • FDC {fdc}", Decimal(100), (energy,), fdc=fdc)
    return Entry("Sabah", at, tuple(Line(item, Decimal(g)) for g in grams))


def test_repeated_items_keep_unchanged_portions_and_fractional_grams():
    before = [meal(10, 20, 10)]
    assert not changes(before, [meal(20, 10, 10)])
    row, = changes(before, [meal(20, "12.0001", 10)])
    assert (row["before"], row["after"]) == ("10", "12.0001")
    assert (row["food"], row["fdc"]) == ("Test", "123")


def test_no_invented_pairs_for_multiple_replacements():
    rows = changes([meal(10, 20)], [meal(30, 40)])
    assert [(r["before"], r["after"]) for r in rows] == [
        ("10", None), ("20", None), (None, "30"), (None, "40")]


def test_other_meal_or_other_food_is_a_removal_and_addition():
    for replacement in [meal(10, at="10:00"), meal(10, fdc="456")]:
        removed, added = changes([meal(10)], [replacement])
        assert removed["after"] is None and added["before"] is None
    row, = changes([meal(10), meal(20)], [meal(10), meal(30)])
    assert row["occurrence"] == 2
