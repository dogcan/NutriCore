from dataclasses import replace
from datetime import date
from decimal import Decimal as D, localcontext
from fractions import Fraction

import pytest

from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.menu_shopping import PurchaseBasis, ingredients
from app.engine.nutrient_totals import total


DAY = date(2026, 12, 30)
VALUES = (Nutrient("x", "X", "g", total([D(1)])),)
FOOD = Item("A", D(100), VALUES, fdc="a", source="v1")
BATCH = Item("B", D(300), VALUES, servings=3, recipe_id=2, recipe_revision=4,
             source="B v4", ingredients=(("a", "v1", D(200)), ("b", "v1", D(250))))
BASIS = PurchaseBasis("a", "v1", D(80), D(100), "Kurgusal ölçüm", D(250))


def rows(*lines, bases=()):
    return ingredients([(DAY, (Entry("Öğle", "12:00", lines),))], bases=bases)


def test_final_yield_and_fractional_servings_merge_only_identical_sources():
    gram = Line(BATCH, D(50))
    portion = Line(BATCH, D("0.5"), "porsiyon")
    with localcontext() as ctx:
        ctx.prec = 3
        a, other, b = rows(gram, portion, Line(FOOD, D(25)),
                           Line(replace(FOOD, source="v2"), D(10)), bases=(BASIS,))
    assert a.net_g == Fraction(200, 3) + 25
    assert a.raw_g == Fraction(1375, 12) and a.packages == 1
    assert [c.net_g for c in a.contributions] == [Fraction(100, 3), Fraction(100, 3), 25]
    assert (other.source, other.net_g, other.raw_g, other.packages) == ("v2", 10, None, None)
    assert b.net_g == Fraction(250, 3)
    assert b.contributions[0].revision == 4


@pytest.mark.parametrize("grams,count", [("99.9999", 1), ("100", 1), ("100.0001", 2)])
def test_round_up_only_after_aggregation(grams, count):
    lines = Line(FOOD, D(100)), Line(FOOD, D(grams))
    row, = rows(*lines, bases=(BASIS,))
    assert row.packages == count
    unpacked, = rows(*lines, bases=(replace(BASIS, package_g=None),))
    assert unpacked.raw_g == row.raw_g and unpacked.packages is None


def test_unknown_or_ambiguous_conversion_and_incomplete_recipe():
    for patch in (dict(evidence=" "), dict(net_g=D(0)), dict(raw_g=D("NaN")),
                  dict(package_g=D("Infinity")), dict(package_g=-1)):
        with pytest.raises(ValueError):
            replace(BASIS, **patch)
    with pytest.raises(ValueError, match="birden çok"):
        rows(Line(FOOD, D(10)), bases=(BASIS, BASIS))
    with pytest.raises(ValueError, match="malzemeleri"):
        rows(Line(replace(BATCH, ingredients=()), D(10)))
