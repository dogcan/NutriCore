"""Carbohydrate servings and optional observations for fictional meals."""
from decimal import Decimal as D

from app.engine.macros import number
from app.clinical.diabetes import complete, difference

# CDC Carb Counting, "How do you count carbs?" Approximate serving size.
GRAMS_PER_EXCHANGE = D(15)


def exchanges(grams):
    return None if grams is None else grams / GRAMS_PER_EXCHANGE


def optional(record, key, label):
    raw = record.get(key, "")
    if raw == "":
        return None
    try:
        value = number(raw)
        if value == 0 and key != "estimate":
            raise ValueError
        return value
    except ValueError:
        raise ValueError(f"{label} • En çok iki ondalık basamak kullan. "
                         "Tahmin dışında değerler pozitif olmalı.") from None


def observations(record, amount):
    if not isinstance(record, dict):
        raise ValueError("Öğün gözlemlerini kontrol et.")
    estimate = optional(record, "estimate", "KH tahmini")
    ratio = optional(record, "ratio", "İ/K")
    sensitivity = optional(record, "sensitivity", "İDF")
    before = optional(record, "before", "Öğün öncesi glukoz")
    after = optional(record, "after", "Öğün sonrası glukoz")
    minutes = optional(record, "minutes", "Ölçüm zamanı")
    if (after is None) != (minutes is None) or (minutes and minutes != int(minutes)):
        raise ValueError("Öğün sonrası glukozu ve öğün başlangıcından geçen tam dakikayı birlikte gir.")
    return {"estimate": estimate, "error": difference(amount, estimate),
            "ratio": ratio, "sensitivity": sensitivity, "before": before,
            "after": after, "minutes": minutes, "delta": difference(after, before)}


def count(entries, day, records=None):
    if records is not None and (not isinstance(records, list) or len(records) != len(entries)):
        raise ValueError("Gözlemleri güncel öğünlerle eşleştir.")
    rows = []
    for index, (entry, meal) in enumerate(zip(entries, day.meals, strict=True)):
        foods = []
        for line in entry.lines:
            nutrient = next((n for n in line.item.nutrients if n.code == "carb_total"), None)
            if nutrient and nutrient.unit != "g":
                raise ValueError("Toplam KH birimi gram olmalı.")
            value = line.scaled(nutrient.value) if nutrient else None
            grams = value.complete_amount if value else None
            foods.append((line.item.label, line.grams, value, exchanges(grams)))
        amount = complete(meal, "carb_total", "g")
        try:
            observation = observations(records[index], amount) if records is not None else None
        except ValueError as exc:
            raise ValueError(f"{index+1}. {entry.name} • {exc}") from exc
        rows.append((foods, amount, exchanges(amount), observation))
    # Convert the unrounded daily total once. Never add rounded serving counts.
    return rows, exchanges(complete(day, "carb_total", "g"))
