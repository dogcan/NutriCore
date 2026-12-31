"""Adult educational scenarios, independent of medication and active case."""
from decimal import Decimal as D

from app.engine.macros import number

FIBER_PER_1000 = D(14)  # ADA 2027, Table 5.2, recommendation 5.24
PROFILES = {"T1": "Tip 1 diyabet", "T2": "Tip 2 diyabet"}


def complete(group, code, unit):
    nutrient = next((n for n in group.nutrients if n.code == code), None)
    if nutrient is None:
        return None
    if nutrient.unit != unit:
        raise ValueError(f"Beklenen birim {unit} • {code}")
    return nutrient.value.complete_amount


def target(raw):
    if raw == "":
        return None
    return number(raw)


def difference(amount, goal):
    return None if amount is None or goal is None else amount - goal


def validate_scope(scenario):
    profile = scenario.get("profile")
    if profile not in PROFILES:
        raise ValueError("Doğrulanmış diyabet tipini seç.")
    age = str(scenario.get("age", ""))
    if not age.isascii() or not age.isdigit() or len(age) > 3 or not 20 <= int(age) <= 120:
        raise ValueError("Yaşı 20–120 arasında tam yıl olarak gir.")
    if scenario.get("scope") is not True or scenario.get("matched") is not True:
        raise ValueError("Örnek kapsamını ve günlük planı doğrula.")
    return profile


def evaluate(day, scenario):
    profile = validate_scope(scenario)
    energy = complete(day, "energy", "kcal")
    carbs = complete(day, "carb_total", "g")
    fiber = complete(day, "fiber", "g")
    minimum = energy * FIBER_PER_1000 / 1000 if energy else None
    meets = None if minimum is None or fiber is None else fiber >= minimum

    goals = scenario.get("goals", [""] * len(day.meals))
    if not isinstance(goals, list) or len(goals) != len(day.meals):
        raise ValueError("Öğün hedeflerini güncel planla eşleştir.")
    rows = []
    for meal, raw in zip(day.meals, goals, strict=True):
        amount = complete(meal, "carb_total", "g")
        row = {"carbs": amount}
        if profile == "T1":
            goal = target(raw)
            row.update(goal=goal, difference=difference(amount, goal),
                       protein=complete(meal, "protein", "g"), fat=complete(meal, "fat", "g"))
        else:
            row["share"] = amount * 100 / carbs if carbs and amount is not None else None
        rows.append(row)

    totals = []
    for label, key, value in (("Toplam KH (g)", "carbs", carbs), ("Enerji (kcal)", "energy", energy)):
        goal = target(scenario.get(key, "")) if profile == "T2" else None
        if key == "energy" and goal == 0:
            raise ValueError("Enerji hedefi pozitif olmalı.")
        totals.append((label, value, goal, difference(value, goal)))
    return rows, totals, fiber, minimum, meets
