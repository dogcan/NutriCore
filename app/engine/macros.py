"""Three energy sources only. Bounds are percentages of total energy."""
from decimal import Decimal as D
import re

NAMES = ("Karbonhidrat", "Protein", "Yağ")
FACTORS = (4, 4, 9)
PROFILES = {
    "1": ("Ders", ((45,60),(15,20),(25,30)), "Kullanıcı tanımlı ders aralıkları"),
    "2": ("TÜBER 2022", ((45,60),(10,20),(20,35)),
          "https://hsgm.saglik.gov.tr/media/attachments/2025/05/12/turkiye-beslenme-rehberi-2022.pdf#page=10"),
    "3": ("AMDR 19+", ((45,65),(10,35),(20,35)),
          "https://www.canada.ca/en/health-canada/services/food-nutrition/healthy-eating/dietary-reference-intakes/tables/reference-values-macronutrients.html"),
}


def number(value):
    raw = str(value).strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,5}(?:\.[0-9]{1,2})?", raw):
        raise ValueError("En fazla iki ondalıklı pozitif sayı veya sıfır gir.")
    return D(raw)


def feasible(*profiles):
    if not profiles or any(len(p) != 3 for p in profiles):
        raise ValueError("Üç makro aralığı gerekli.")
    limits = []
    for name, pairs in zip(NAMES, zip(*profiles)):
        bounds = [(number(a), number(b)) for a,b in pairs]
        if any(not 0 <= a <= b <= 100 for a,b in bounds):
            raise ValueError(f"{name} alt ve üst sınırlarını kontrol et.")
        lo, hi = max(a for a,b in bounds), min(b for a,b in bounds)
        if lo > hi:
            raise ValueError(f"{name} için ortak aralık yok.")
        limits.append((lo,hi))
    low, high = map(sum, zip(*limits))
    if not low <= 100 <= high:
        raise ValueError(f"Toplam %{low}–{high}. Bu sınırlarla %100 mümkün değil.")
    return tuple((max(a,100-high+b),min(b,100-low+a)) for a,b in limits)


def distribute(energy, bounds, shares):
    ranges = feasible(bounds)
    kcal = number(energy)
    values = tuple(map(number, shares))
    if kcal <= 0 or len(values) != 3 or sum(values) != 100 or max(values)>100:
        raise ValueError("Enerji pozitif, üç yüzdenin toplamı 100 olmalı.")
    for name,v,(lo,hi) in zip(NAMES,values,ranges):
        if not lo <= v <= hi:
            raise ValueError(f"{name} %{v} hedef dışında. Uygun aralık %{lo}–{hi}.")
    return tuple((kcal*v/100, kcal*v/(100*f), kcal*lo/(100*f), kcal*hi/(100*f))
                 for v,(lo,hi),f in zip(values,ranges,FACTORS))
