"""Daily volumes in mL. Sweat rate in mL/hour."""
from app.engine.macros import number


def value(raw, ceiling, positive=False):
    n = number(raw)
    if n > ceiling or (positive and not n):
        raise ValueError(f"Birim veya değer hatası. Uygulama üst sınırı {ceiling}.")
    return n


def intake(water, other_water, food_water):
    beverages = value(water,30000) + value(other_water,30000)
    return beverages, beverages + value(food_water,30000)


def reference(age, sex):
    if age < 18 or sex not in ("female","male"):
        raise ValueError("Yetişkin referansı seçilemedi.")
    total, drinks = (2000,1600) if sex=="female" else (2500,2000)
    return total, drinks if age>=65 else None


def classroom(weight, energy):
    kg = value(weight,500,True)
    return kg*30, kg*35, value(energy,20000,True)


def sweat(before, after, minutes, drinking, urine):
    start, end = (value(w,500,True) for w in (before,after))
    duration = value(minutes,1440,True)
    loss = (start-end)*1000 + value(drinking,30000) - value(urine,30000)
    if loss < 0:
        raise ValueError("Negatif ter kaybı. Tartı, sıvı ve idrar verilerini kontrol et.")
    return loss, loss*60/duration, (start-end)*100/start


def recorded_balance(inputs, urine, other):
    return value(inputs,50000)-value(urine,50000)-value(other,50000)


def restricted(case, stress):
    c = case.clinical
    return stress or c.fluid!="clear" or any((c.diagnoses,c.operations,c.drugs,c.symptoms,c.swallowing))
