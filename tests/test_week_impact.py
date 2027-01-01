from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import total
from app.services.desktop_week import _measurements, _quantities, _shopping_impact, _week_cost


FOOD = Item("Kurgusal", Decimal(100), (Nutrient("x", "X", "g", total([Decimal(1)])),),
            fdc="a", source="v1")
NAMES = {("a", "v1"): "A", ("a", "v2"): "B"}


def impact(old, new, *, price="12,05", package="125"):
    measurement = dict(fdc="a", source="v1", raw="100", net="80", package=package, evidence="Ölçüm",
                       price=dict(amount=price, currency="TRY", date="2027-01-01", source="Fiyat", region="Ankara"))
    conversions, prices = _measurements([measurement], [dict(fdc="a", source="v1")])

    def week(lines):
        return _quantities([(date(2027, 1, i), (Entry("A", "12:00", (line,)),))
                            for i, line in enumerate(lines, 1)], conversions)

    return _shopping_impact(week(old), week(new), prices, NAMES, {})


def food(g):
    return Line(FOOD, Decimal(g))


@pytest.mark.parametrize("current, proposed, delta", [
    (100, 150, "1205"), (150, 100, "-1205"), (150, 200, "0"), (200, "200.0001", "1205"),
])
def test_price_change_rounds_full_week_not_individual_days_or_difference(current, proposed, delta):
    result = impact([food(50), food(Decimal(current)-50)], [food(50), food(Decimal(proposed)-50)])
    row, = result["changes"]
    assert result["missing"] == 0 and row["deltaCents"] == result["deltaCents"] == delta
    if current == 100:
        assert row["before"]["rawGrams"] == "125" and row["before"]["packages"] == "1"
        assert row["after"]["rawGrams"] == "375/2" and row["after"]["packages"] == "2"


def test_recipe_fraction_crosses_package_threshold_even_when_displays_match():
    recipe = replace(FOOD, fdc=None, source="Tarif", recipe_id=1, recipe_revision=1, servings=3,
                     ingredients=(("a", "v1", Decimal(1)),))
    result = impact([food("0.3328")], [Line(recipe, Decimal(1), "porsiyon")], package="0.416")
    row, = result["changes"]
    assert row["before"]["display"] == row["after"]["display"] == "≈0.33"
    assert row["grams"] == "1/1875" and row["display"] == "<0.01"
    assert row["after"]["grams"] == "1/3" and result["deltaCents"] == "1205"


def test_no_change_zero_price_missing_source_and_large_integer_totals_remain_distinct():
    assert impact([food(50), food(50)], [food(100)]) == dict(changes=[], missing=0, deltaCents="0")
    assert impact([food(100)], [food(150)], price="0")["deltaCents"] == "0"
    mixed = impact([food(100)], [Line(replace(FOOD, source="v2"), Decimal(100))])
    assert mixed["deltaCents"] is None and mixed["missing"] == 1
    assert mixed["changes"][0]["deltaCents"] == "-1205" and "deltaCents" not in mixed["changes"][1]
    large = impact([food(100)], [food(200)], price="999999999.99", package="0.0001")
    assert large["deltaCents"] == str(1250000 * 99999999999)


def test_unchanged_missing_price_does_not_cancel_out_of_the_week_totals():
    basis = dict(fdc="a", source="v1", raw="100", net="100", package="100", evidence="Ölçüm",
                 price=dict(amount="12,05", currency="TRY", date="2027-01-01", source="Fiyat", region="Ankara"))
    conversions, prices = _measurements([basis], [dict(fdc="a", source="v1")])

    def quantities(grams):
        other = Line(replace(FOOD, source="v2"), Decimal(50))
        return _quantities([(date(2027, 1, 1), (Entry("A", "12:00", (food(grams), other)),))], conversions)

    before, after = quantities(100), quantities(101)
    assert _shopping_impact(before, after, prices, NAMES, {})["deltaCents"] == "1205"
    for items, subtotal in ((before, "1205"), (after, "2410")):
        assert _week_cost(items, prices, NAMES, {}) == dict(
            count=2, knownCents=subtotal, totalCents=None, missing=[dict(fdc="a", source="v2", name="B")])


def test_week_cost_distinguishes_free_missing_and_beyond_js_integer_precision():
    basis = dict(fdc="a", source="v1", raw="100", net="100", package="0.0001", evidence="Ölçüm",
                 price=dict(amount="0", currency="TRY", date="2027-01-01", source="Etiket", region="Ankara"))
    conversions, prices = _measurements([basis], [dict(fdc="a", source="v1")])
    items = _quantities([(date(2027, 1, 1), (Entry("A", "12:00", (food(100),)),))], conversions)
    assert _week_cost(items, prices, NAMES, {}) == dict(count=1, knownCents="0", totalCents="0", missing=[])
    assert _week_cost(items, {}, NAMES, {})["totalCents"] is None
    assert _week_cost(items, {("a", "v1"): 99999999999}, NAMES, {})["totalCents"] == "99999999999000000"
