"""Fictional T2 exercise using the editor's gram constraints for each date."""
from decimal import Decimal
from fractions import Fraction

from app.clinical.diabetes import validate_scope
from app.services import menu_limits


def weekly_fields(scenario, weekly, settings):
    if "weekType2Carbs" not in scenario:
        return {}
    fields = scenario["weekType2Carbs"]
    if (not weekly or "type2Carbs" in scenario or not isinstance(fields, dict)
            or fields.keys() - settings.keys()):
        raise ValueError("Haftalık KH beyanları yalnız seçilen haftanın yedi tarihine ait olmalı.")
    for day in settings:
        if day not in fields or not isinstance(fields[day], dict) or "limits" not in fields[day]:
            raise ValueError(f"{day} · Toplam KH beyanı veya öğün sınırları eksik.")
    return fields


def dated_limits(common, limits, meals):
    """Keep stronger endpoints, with one canonical rule per side for search and diagnostics."""
    if not isinstance(limits, list):
        raise ValueError("Her öğünün tarihli toplam KH sınırlarını kontrol et.")
    extra = menu_limits.meal_rules([{"carb_total": item} for item in limits], meals)
    merged = {rule.key: rule for rule in common}
    for rule in extra:
        previous = merged.get(rule.key)
        if (previous is None or (rule.sign == ">=" and rule.limit > previous.limit)
                or (rule.sign == "<=" and rule.limit < previous.limit)):
            merged[rule.key] = rule
    for i, meal in enumerate(meals, 1):
        low, high = (merged.get(f"carb_total:{side}:{i}") for side in ("low", "high"))
        if low and high and low.limit > high.limit:
            raise ValueError(f"{i}. öğün · {meal['name']} · Ortak ve tarihli KH sınırları çelişiyor. "
                             f"{low.limit} > {high.limit} g.")
    return tuple(merged.values())


def displayed_limits(rules, meals):
    bounds = [dict(low="", high="") for _ in meals]
    for rule in rules:
        if rule.meal and rule.code == "carb_total":
            bounds[rule.meal-1]["low" if rule.sign == ">=" else "high"] = str(rule.limit)
    return bounds


def validate(fields, *, client, case, day, age, meals, rules):
    expected = {"client", "case", "date", "profile", "code", "unit", "schedule",
                "source", "scope", "matched", "approved"}
    if not isinstance(fields, dict) or fields.keys() != expected or fields["profile"] != "T2":
        raise ValueError("Kurgusal Tip 2 örneğini ve toplam KH alanlarını kontrol et.")
    if (fields["client"], fields["case"], fields["date"]) != (client, case, day.isoformat()):
        raise ValueError("Toplam KH hedefi açık danışana, vaka sürümüne ve plan gününe ait olmalı.")
    if fields["schedule"] != [dict(name=m["name"], at=m["at"]) for m in meals]:
        raise ValueError("Toplam KH sınırlarını güncel öğün sırası ve saatleriyle eşleştir.")
    validate_scope(dict(profile=fields["profile"], age=age, scope=fields["scope"], matched=fields["matched"]))
    if fields["code"] != "carb_total" or fields["unit"] != "g":
        raise ValueError("Yalnız gram cinsinden toplam KH kullanılabilir.")
    source = fields["source"]
    if (fields["approved"] is not True or not isinstance(source, str)
            or not 1 <= len(source.strip()) <= 160 or not source.strip().isprintable()):
        raise ValueError("Toplam KH hedeflerinin kaynağını 1–160 karakterle yaz ve onayla.")
    bounds = {(r.meal, r.sign) for r in rules if r.code == "carb_total" and r.unit == "g"}
    if (None, "<=") not in bounds:
        raise ValueError("Günlük toplam KH hedefini zorunlu olarak işaretle.")
    for i, meal in enumerate(meals, 1):
        if not any((i, sign) in bounds for sign in (">=", "<=")):
            raise ValueError(f"{i}. öğün · {meal['name']} için en az bir toplam KH sınırı gir.")


def _percent(value):
    if 0 < value < Fraction(1, 100):
        return "<0.01"
    if Fraction(9999, 100) < value < 100:
        return ">99.99"
    text = format(value, ".2f").rstrip("0").rstrip(".")
    return text if Decimal(text) == value else "≈" + text


def distribution(candidate, rules):
    """Use the exact contributions independently checked by menu_preview._verify."""
    amounts = {}
    for rule, amount in zip(rules, candidate.amounts, strict=True):
        if rule.code != "carb_total":
            continue
        if (rule.unit != "g" or amount is None or amount < 0
                or (rule.meal in amounts and amounts[rule.meal] != amount)):
            raise ValueError("Öğünlerin toplam KH değerleri doğrulanamadı.")
        amounts[rule.meal] = amount
    total = amounts.get(None)
    portions = [amounts.get(i) for i in range(1, len(candidate.entries) + 1)]
    if total is None or None in portions or sum(portions) != total:
        raise ValueError("Öğünlerin toplam KH miktarı gün toplamıyla eşleşmiyor.")
    rows = []
    for grams in portions:
        share = 100 * grams / total if total else None
        rows.append(dict(exactGrams=str(grams), exactPercent=str(share) if share is not None else None,
                         percent=_percent(share) if share is not None else None))
    return dict(exactGrams=str(total), meals=rows)
