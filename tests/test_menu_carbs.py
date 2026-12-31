from dataclasses import replace
from decimal import Decimal
from fractions import Fraction
from itertools import product

import pytest

from app.engine.daily import Entry
from app.engine.meal import Item, Line, Nutrient
from app.engine.menu_search import Rule
from app.engine.nutrient_totals import total
from app.services.menu_carbs import distribution
from app.services.menu_preview import Request, preview


def request(values, unit="g"):
    slots, allowed, rules = [], set(), [Rule("day", "carb_total", "g", ">=", Decimal(0))]
    for i, value in enumerate(values, 1):
        nutrient = Nutrient("carb_total", "KH", unit, total([None if value is None else Decimal(value)]))
        item = Item(str(i), Decimal(100), (nutrient,), fdc=str(i), source="v1")
        slots.append((Entry("Öğün", "10:00", (Line(item, Decimal(100)),)),))
        allowed.add((str(i), "v1"))
        rules.append(Rule(str(i), "carb_total", "g", ">=", Decimal(0), i))
    return Request("client", "case", "catalog", "rules", tuple(slots), tuple(rules),
                   frozenset(allowed), frozenset())


def test_exact_distribution_with_zero_unknown_and_fractional_contributions():
    for values in product((None, "0", "1", "2.5"), repeat=3):
        req = request(values)
        result = preview(req)
        if None in values:
            assert result.incomplete == 1 and not result.candidates
            continue
        candidate, = result.candidates
        report = distribution(candidate, req.rules)
        grams = [Fraction(value) for value in values]
        assert Fraction(report["exactGrams"]) == sum(grams)
        for amount, row in zip(grams, report["meals"], strict=True):
            assert Fraction(row["exactGrams"]) == amount
            if sum(grams):
                assert Fraction(row["exactPercent"]) == amount * 100 / sum(grams)
            else:
                assert row["percent"] is row["exactPercent"] is None


def test_share_rounding_does_not_hide_small_contributions():
    req = request(("1", "1", "1"))
    candidate, = preview(req).candidates
    rows = distribution(candidate, req.rules)["meals"]
    assert all(r["percent"] == "≈33.33" and r["exactPercent"] == "100/3" for r in rows)
    req = request(("0.0001", "99.9999"))
    candidate, = preview(req).candidates
    assert [r["percent"] for r in distribution(candidate, req.rules)["meals"]] == ["<0.01", ">99.99"]


def test_wrong_unit_or_inconsistent_meal_checks_abort():
    with pytest.raises(ValueError, match="Birim"):
        preview(request(("10",), unit="mg"))
    req = request(("1", "2"))
    candidate, = preview(req).candidates
    with pytest.raises(ValueError, match="eşleşmiyor"):
        distribution(replace(candidate, amounts=(Fraction(4), *candidate.amounts[1:])), req.rules)
    with pytest.raises(ValueError, match="doğrulanamadı"):
        distribution(replace(candidate, amounts=(*candidate.amounts, Fraction(1))),
                     (*req.rules, replace(req.rules[-1], key="high", sign="<=", limit=Decimal(3))))
