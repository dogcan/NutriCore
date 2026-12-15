"""Compare independent constraints without making a prescription."""
from dataclasses import dataclass
from decimal import Decimal as D
from app.engine.adjusted_weight import calculate_reference_weight, calculate_adjusted_weight
from app.engine.composition import calculate
from app.engine.anthropometry import bmi_decimal
from app.engine.fluid import restricted
from app.references import LINKS
from app.engine.macros import feasible, number


@dataclass(frozen=True)
class Comparison:
    grams: tuple
    macro: tuple
    overlap: tuple | None
    reference: bool


def compare_protein(kg, energy, bounds, low, high=None):
    mass, kcal, lower = map(number, (kg, energy, low))
    upper = lower if high is None else number(high)
    if not (0 < mass <= 500 and 0 < kcal <= 20000 and 0 < lower <= upper <= 5):
        raise ValueError("Girdi sınırlarını kontrol et. kg 0–500, kcal 0–20000, g/kg 0–5. Sıfır kabul edilmez.")
    a,b = feasible(bounds)[1]
    macro = (kcal*a/400, kcal*b/400)
    grams = (mass*lower, mass*upper)
    left, right = max(grams[0],macro[0]), min(grams[1],macro[1])
    return Comparison(grams, macro, (left,right) if high is not None and left<=right else None,
                      high is None)


def current_weight(case):
    if restricted(case, False) or case.previous or not D("18.5") <= bmi_decimal(case.patient) < 30:
        raise ValueError("Öykü, sıvı durumu veya BKİ nedeniyle otomatik kilo aktarımı kapalı. Bağımsız ders örneğini kullan.")
    return case.patient.weight_kg


def guide_for(key, kind, active_age=None):
    if key not in GUIDES or (active_age is not None and key not in ("1", "2", "3")):
        raise ValueError("Bu senaryoda profil kullanılamıyor.")
    if active_age is not None and key == "2" and active_age <= 65:
        raise ValueError("Bu profil 65 yaş üzeri içindir.")
    if key in ("1", "2", "3") and kind != "1":
        raise ValueError("Bu örnek güncel vücut ağırlığı içindir.")
    if key == "6" and kind != "3":
        raise ValueError("Bu özel örnek düzeltilmiş ağırlık gerektirir.")
    return GUIDES[key]


def grams_per_kg(grams, weight):
    return grams / D(str(weight))


def energy_shares(overlap, energy):
    return tuple(400 * value / energy for value in overlap)


def weight_comparisons(case, grams):
    p = case.patient
    kg = D(str(p.weight_kg))
    ref = calculate_reference_weight(patient=p, reference_bmi=25)
    rows = [("Güncel ağırlık",kg),("BKİ 25 referansı",ref)]
    if kg>ref:
        adj = calculate_adjusted_weight(p.weight_kg,ref,0.25)
        rows.append(("Düzeltilmiş (%25)",adj))
    if case.composition and case.composition.fluid=="clear":
        ffm = calculate(p,case.composition).get("FFM")
        if ffm:
            rows.append(("Yağsız kütle",ffm))
    return tuple((title, weight, grams_per_kg(grams, weight)) for title, weight in rows)


# Each tuple describes a teaching population, not a diagnosis inferred from notes.
GUIDES = {
    "1": ("Sağlıklı yetişkin • EFSA PRI", "0.83", None,
          LINKS["efsa_dri"]),
    "2": ("Sağlıklı ileri yaş (>65) • PROT-AGE, üst sınır değildir", "1", "1.2",
          LINKS["protage"]),
    "3": ("Sağlıklı egzersiz yapan yetişkin • ISSN", "1.4", "2",
          LINKS["issn"]),
    "4": ("Stabil KBH G3–G5, diyaliz yok • KDIGO 2024, 2C", "0.8", None,
          LINKS["kdigo_protein"]),
    "5": ("Metabolik olarak stabil idame hemodiyalizi veya periton diyalizi • KDOQI 2020",
          "1", "1.2",LINKS["kdoqi"]),
    "6": ("Fazla kilo/obezite ve kompanse siroz, kilo kaybı programı • ESPEN/UEG",
          "1.2","1.5",LINKS["espen_obesity"]),
}
