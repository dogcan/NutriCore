"""Independent rational check of synthetic gram, portion and energy-share calculations."""
from decimal import Decimal
from fractions import Fraction
from itertools import product

import pytest

from app.engine.daily import Entry, analyze_day
from app.engine.meal import Item, Line, Nutrient
from app.engine.nutrient_totals import contribution, total


@pytest.mark.parametrize("grams", ["0", "-0.01", "NaN", "Infinity", "-Infinity", "", None])
def test_both_scaling_directions_require_valid_mass(grams):
    for amount in (None, Decimal("0"), Decimal("12.5")):
        with pytest.raises(ValueError, match="gram"):
            contribution(amount, grams)
        with pytest.raises(ValueError, match="gram"):
            total([amount]).per100(grams)


@pytest.mark.parametrize("grams", ["0.001", "99.999", "100", "100.001", "1250"])
def test_usda_portion_scaling_preserves_unknowns(grams):
    amount = contribution("12.5", grams)
    assert Fraction(amount) == Fraction(grams) / 8
    scaled = total([amount, None]).per100(grams)
    assert scaled.amount == Decimal("12.5")
    assert scaled.gaps == (2,)
    assert scaled.complete_amount is None


@pytest.mark.parametrize("values", tuple(product((None, "0", "137.0125"), repeat=3)))
def test_partial_totals_and_portion_equivalence(values):
    # Each synthetic recipe weighs 250 g and has four portions.
    servings = ("0.25", "1.75", "2.5")
    grams = ("15.625", "109.375", "156.25")
    items = []
    expected = []
    for value, weight in zip(values, grams, strict=True):
        energy = total([contribution(value, 250)])
        items.append(Item("Example", Decimal(250), (Nutrient("energy", "Energy", "kcal", energy),), 4))
        expected.append(None if value is None else Fraction(value) * Fraction(weight) / 100)

    def day(quantities, unit):
        lines = [Line(item, Decimal(q), unit) for item, q in zip(items, quantities, strict=True)]
        return analyze_day((Entry("A", "08:00", tuple(lines[:2])), Entry("B", "12:00", (lines[2],))))

    result = day(grams, "g")
    assert day(servings, "porsiyon") == result
    assert Fraction(result.grams) == sum(map(Fraction, grams))
    energy = result.nutrients[0].value
    known = [value for value in expected if value is not None]
    gaps = tuple(i for i, group in enumerate((expected[:2], expected[2:]), 1) if None in group)
    assert energy.gaps == gaps
    assert (None if energy.amount is None else Fraction(energy.amount)) == (sum(known) if known else None)
    assert energy.complete_amount == (None if gaps else sum(known))
    if gaps or not sum(known):
        assert result.energy_shares is None
    else:
        for share, subtotal in zip(result.energy_shares, (sum(known[:2]), known[2]), strict=True):
            assert abs(Fraction(share) - 100 * subtotal / sum(known)) < Fraction(1, 10**24)
