"""Read-only evidence for desktop menu decisions. Never changes the search."""
from fractions import Fraction

from app.services.desktop_plan import target_decimal


def _number(value):
    # Keep small margins and non-terminating quantities distinct from equality.
    text = format(value, ".6f")
    return text.rstrip("0").rstrip(".") if Fraction(text) == value else str(value)


def _comparison(rule, value, sodium, type2):
    limit = rule.limit
    card = "HEDEF-01"
    if rule.code == "na":
        # The search tests food alone. Report both sides on the declared daily basis.
        card = "NA-03"
        value += Fraction(sodium.budget.outside_mg)
        limit = sodium.budget.upper_mg
    elif type2 and rule.code == "carb_total":
        card = "KH-04"
    return dict(key=rule.key, card=card, meal=rule.meal, code=rule.code, unit=rule.unit,
                sign=rule.sign, limit=target_decimal(limit), value=_number(value),
                gap=_number(abs(value - Fraction(limit))))


def selection(request, candidate, first, sodium, type2):
    # Ranking-only targets have a synthetic >= 0 completeness check, no high rule.
    required = {r.code for r in request.rules if r.meal is None and r.sign == "<="}
    priorities = [
        dict(code=t.code, unit=t.unit, required=t.code in required,
             distance=_number(distance), firstDistance=_number(best))
        for t, distance, best in zip(request.targets, candidate.distances, first.distances, strict=True)
    ]
    checks = [
        _comparison(rule, value, sodium, type2)
        for rule, value in zip(request.rules, candidate.amounts, strict=True)
        if rule.meal is not None or rule.code == "na" or rule.code in required
    ]
    return dict(priorities=priorities, checks=checks)


def conflict(result, sodium):
    # A group can miss several KH bounds. Do not combine their extrema into a menu.
    return [dict(_comparison(item.rule, Fraction(item.closest), sodium, True), count=item.count)
            for item in result.single_failures if item.rule.code in ("na", "carb_total")]


def carb_overlaps(result):
    """Keep whole sets of missed KH bounds together, without inventing a closest day."""
    rules = {r.key: dict(key=r.key, meal=r.meal, sign=r.sign, limit=target_decimal(r.limit))
             for r in result.request.rules if r.code == "carb_total"}
    groups = [(keys, count) for keys, count in result.rule_overlaps if keys[0] in rules]
    if not groups:
        return None
    # The engine orders ties by rule keys. Limit the detail sent to the editor.
    groups.sort(key=lambda group: group[1], reverse=True)
    return dict(groups=[dict(count=count, bounds=[r for key, r in rules.items() if key in keys])
                        for keys, count in groups[:5]],
                remaining=sum(count for _, count in groups[5:]))
