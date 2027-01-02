"""Optional inclusive meal bounds for a fictional day in the desktop editor."""
from decimal import Decimal
from math import prod
import re

from app.engine.meal import analyze
from app.engine.menu_search import OPERATORS, Rule, intersect
from app.engine.optimization import FIELDS
from app.services.desktop_plan import target_decimal
from app.services.menu_daily import UNITS


def _number(raw, label):
    if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{1,6}([.,][0-9]{1,4})?", raw):
        raise ValueError(f"{label} için negatif olmayan, en fazla dört ondalıklı sayı gir.")
    return Decimal(raw.replace(",", "."))


def meal_rules(rows, meals):
    if not isinstance(rows, list) or len(rows) != len(meals):
        raise ValueError("Öğün sınırlarını her öğün için yeniden kontrol et.")
    rules = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() - UNITS.keys():
            raise ValueError(f"{i}. öğünde tanımsız sınır.")
        for code, unit in UNITS.items():
            if code not in row:
                continue
            fields = row[code]
            label = f"{i}. öğün · {FIELDS[code][0]}"
            if not isinstance(fields, dict) or fields.keys() != {"low", "high"}:
                raise ValueError(f"{label} sınırlarını kontrol et.")
            low, high = (None if fields[k] == "" else _number(fields[k], label) for k in ("low", "high"))
            if low is not None and high is not None and low > high:
                raise ValueError(f"{label} alt sınırı üst sınırdan büyük. {low} > {high} {unit}.")
            if low is not None:
                rules.append(Rule(f"{code}:low:{i}", code, unit, ">=", low, i))
            if high is not None:
                rules.append(Rule(f"{code}:high:{i}", code, unit, "<=", high, i))
    return tuple(rules)


def check_bounds(daily, rules, meals, fixed=None, replacements=()):
    """A missing upper bound leaves the sum unbounded. Partial locks only raise minima."""
    if not rules:
        return
    bounds = {(r.code, r.meal, r.sign): r.limit for r in rules}
    for i, values in (fixed or {}).items():
        for code, unit in UNITS.items():
            value = values[code]
            low = bounds.get((code, i, ">="))
            high = bounds.get((code, i, "<="))
            if high is not None and value > high or (
                    i - 1 not in replacements and low is not None and value < low):
                sign, limit = (">", high) if high is not None and value > high else ("<", low)
                raise ValueError(f"{i}. öğün · {meals[i-1]['name']} · Kilitli satırlar "
                                 f"{FIELDS[code][0]} sınırıyla çelişiyor. "
                                 f"{target_decimal(value)} {sign} {limit} {unit}.")
            bounds[code, i, ">="] = max(value, low or Decimal(0))
            if i - 1 not in replacements:
                bounds[code, i, "<="] = value
    for rule in daily:
        if rule.code not in UNITS:
            # The optional daily sodium check has no per-meal bounds.
            continue
        upper = rule.sign == "<="
        parts = []
        for i, meal in enumerate(meals, 1):
            other = ">=" if upper else "<="
            value = bounds.get((rule.code, i, other))
            if value is not None and (not upper or value > 0):
                parts.append((meal["name"], value))
        if not upper and len(parts) != len(meals):
            continue
        total = sum((value for _, value in parts), Decimal(0))
        if (total > rule.limit if upper else total < rule.limit):
            text = " + ".join(f"{name} {target_decimal(v)}" for name, v in parts)
            kind, sign, side = ("en az", ">", "üst") if upper else ("en çok", "<", "alt")
            raise ValueError(f"{FIELDS[rule.code][0]} için öğünler toplamı {kind} "
                             f"{target_decimal(total)} {rule.unit} ({text}). "
                             f"Günlük {side} sınırla çelişiyor. "
                             f"{target_decimal(total)} {sign} {rule.limit} {rule.unit}.")


def failed_intervals(rules, result):
    """Explain a completed search with no matches, counting only fully known days."""
    if not result.violations or result.candidates:
        return {}
    counts = dict(result.failures)
    gaps = []
    separate = True
    for interval in intersect(rules):
        below = counts.get(interval.lower.key, 0) if interval.lower else 0
        above = counts.get(interval.upper.key, 0) if interval.upper else 0
        # A complete day cannot be both below and above one valid interval.
        if below + above == result.violations:
            separate = False
            if below and above:
                gaps.append(dict(code=interval.code, meal=interval.meal, unit=interval.unit,
                                 low=target_decimal(interval.lower.limit), high=target_decimal(interval.upper.limit),
                                 below=below, above=above))
    singles = []
    for item in result.single_failures:
        rule = item.rule
        singles.append(dict(key=rule.key, meal=rule.meal, code=rule.code, unit=rule.unit,
                            sign=rule.sign, limit=target_decimal(rule.limit), count=item.count,
                            closest=target_decimal(item.closest)))
    return dict(gaps=gaps, separate=separate, singleFailures=singles,
                multipleFailures=result.violations - sum(item.count for item in result.single_failures))


def _extend(spans, meal, amounts):
    for code, value in amounts.items():
        if value is not None:
            low, high = spans.get((meal, code), (value, value))
            spans[meal, code] = min(low, value), max(high, value)


def _ranges(request, spans):
    """Outer bounds for each nutrient separately, before enforcing other constraints."""
    result = []
    for rule in request.rules:
        positions = [rule.meal] if rule.meal else range(1, len(request.slots) + 1)
        if any((i, rule.code) not in spans for i in positions):
            continue
        low = sum(spans[i, rule.code][0] for i in positions)
        high = sum(spans[i, rule.code][1] for i in positions)
        if ((rule.sign == "<=" and low > rule.limit) or (rule.sign == "<" and low >= rule.limit)
                or (rule.sign == ">=" and high < rule.limit)):
            result.append(dict(meal=rule.meal, code=rule.code, unit=rule.unit,
                               low=target_decimal(low), high=target_decimal(high),
                               sign=rule.sign, limit=target_decimal(rule.limit)))
    return result


def _bound(rule):
    return dict(key=rule.key, code=rule.code, unit=rule.unit, sign=rule.sign,
                limit=target_decimal(rule.limit))


def _sample(entry, labels, replacement):
    for index, line in enumerate(entry.lines):
        item = line.item
        name = (labels.get(item.fdc, item.label.removesuffix(f" • FDC {item.fdc}"))
                if item.fdc else item.label.removesuffix(f" • {item.source}"))
        yield dict(name=name, fdc=item.fdc, recipe=item.recipe_id, revision=item.recipe_revision,
                   grams=target_decimal(line.grams), fixed=replacement is not None and replacement != index)


def _examples(groups, labels, replacement):
    # Show one real option per group. Never combine extrema of different options.
    ordered = sorted(groups.items(), key=lambda pair: -pair[1][0])
    examples = []
    for failed, (count, entry, amounts) in ordered[:3]:
        examples.append(dict(count=count, lines=list(_sample(entry, labels, replacement)),
                             bounds=[dict(_bound(r), value=target_decimal(amounts[r.code])) for r in failed]))
    return dict(groups=examples, remaining=sum(row[0] for _, row in ordered[3:]))


def failed_options(result, removed, labels, replacements, control):
    """Explain an empty preview using the same resolved options as the search."""
    request = result.request
    all_spans = {}
    meals = []
    daily = {r.key: r for r in request.rules if r.meal is None}
    for i, (slot, summary) in enumerate(zip(request.slots, result.meal_options, strict=True), 1):
        local = [r for r in request.rules if r.meal == i]
        required = {r.code for r in request.rules if r.meal in (None, i)}
        groups = {}
        eligible = 0
        for j, entry in enumerate(slot, 1):
            control.check()
            if (i, j) in removed:
                continue
            amounts = {n.code: n.value.complete_amount for n in analyze(entry.lines).nutrients
                       if n.code in required}
            _extend(all_spans, i, amounts)
            if any(amounts.get(code) is None for code in required):
                continue
            failed = tuple(r for r in local if not OPERATORS[r.sign](amounts[r.code], r.limit))
            if not failed:
                eligible += 1
                continue
            count, sample, values = groups.get(failed, (0, entry, amounts))
            if len(failed) == 1:
                rule, = failed
                # Larger is closer for a missed minimum, smaller for a missed maximum.
                if OPERATORS[rule.sign](amounts[rule.code], values[rule.code]):
                    sample, values = entry, amounts
            groups[failed] = count + 1, sample, values
        if eligible != summary.counts.unmatched or sum(row[0] for row in groups.values()) != summary.counts.outside:
            raise ValueError("Öğün eleme sayıları doğrulanamadı.")
        if groups or summary.counts.missing:
            meals.append(dict(meal=i, eligible=eligible, missing=summary.counts.missing,
                              **_examples(groups, labels, replacements.get(i - 1))))

    # With no accepted day, every combination surviving local checks fails a daily rule.
    total = prod(summary.counts.unmatched for summary in result.meal_options)
    if total != sum(group.count for group in result.daily_failures):
        raise ValueError("Günlük eleme sayıları doğrulanamadı.")
    ordered = sorted(result.daily_failures, key=lambda group: -group.count)
    days = [dict(count=group.count, bounds=[
        dict(_bound(daily[key]), low=target_decimal(low), high=target_decimal(high))
        for key, low, high in group.bounds]) for group in ordered[:5]]
    report = dict(mealRejected=result.violations - total, dailyRejected=total, meals=meals,
                  dailyGroups=days, remaining=sum(group.count for group in ordered[5:]))
    return dict(ranges=_ranges(request, all_spans), elimination=report)
