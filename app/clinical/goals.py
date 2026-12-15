"""Kurgusal yetişkin senaryoları. Eşikler uygulamanın kapsam sınırlarıdır."""
from app.engine.anthropometry import bmi_decimal
from decimal import Decimal as D
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Goal:
    change: D
    energy: D
    weight: D | None


def eligibility(case):
    c = case.clinical
    if (case.patient.age >= 65 or c.fluid != "clear" or c.diagnoses
            or c.drugs or c.symptoms or c.swallowing or c.operations):
        raise ValueError("Klinik notları ve özel gereksinimleri değerlendir. Otomatik hedef kapalı.")
    if any(i.intent == "unplanned" and i.previous.kg > case.patient.weight_kg
           for i in case.previous):
        raise ValueError("İstemsiz kaybı önce değerlendir.")
    kg = D(str(case.patient.weight_kg))
    bmi = bmi_decimal(case.patient)
    if bmi < D("18.5"):
        raise ValueError("Düşük BKİ için bireysel değerlendirme gerekli.")
    return kg, bmi


def calculate_goal(case, tee, mode, amount=None, percent=None):
    kg, bmi = eligibility(case)
    if not isinstance(tee, D) or not tee.is_finite() or tee <= 0:
        raise ValueError("TEE geçersiz.")
    if mode not in ("1","2","3","4"):
        raise ValueError("Geçersiz senaryo.")
    loss = mode in ("2","3")
    if loss and bmi < 25:
        raise ValueError("Kayıp senaryosu bu sürümde BKİ ≥25 ile sınırlı.")
    if mode == "4" and bmi >= 25:
        raise ValueError("Kazanım senaryosu bu sürümde 18,5 ≤ BKİ <25 ile sınırlı.")
    if mode in ("3","4"):
        raw = str(amount).strip()
        if not re.fullmatch(r"[1-9][0-9]{0,2}", raw) or int(raw) > 500:
            raise ValueError("Uygulama sınırı 1–500 tam kcal/gün. İşaret girme.")
        change = D(raw) * (-1 if loss else 1)
    elif amount is not None:
        raise ValueError("İki enerji değişimi birleştirilemez.")
    else:
        change = -tee * D("0.10") if loss else D(0)
    if abs(change) > 500 or abs(change) > tee * D("0.25"):
        raise ValueError("Değişim uygulama sınırını aşıyor (500 kcal/gün veya TEE'nin %25'i).")
    if tee + change <= 1200:
        raise ValueError("Sonuç 1200 kcal/gün veya altında. Uzman değerlendirmesi gerekli.")
    weight = None
    if percent is not None:
        if not loss or percent not in ("5","10"):
            raise ValueError("Kayıp hedefi için 5 veya 10 gir.")
        weight = kg * (1 - D(percent)/100)
    return Goal(change, tee + change, weight)
