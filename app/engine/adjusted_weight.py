from decimal import Decimal
from math import isfinite

from app.models.patient import Patient


def calculate_reference_weight(
    patient: Patient,
    reference_bmi: float
) -> Decimal:
    """
    Kullanıcı tarafından belirlenen BKİ üzerinden
    referans ağırlık hesaplar.
    """

    if patient.age < 20:
        raise ValueError(
            "Yetişkin hesaplaması için yaş en az 20 olmalı."
        )

    if not isfinite(reference_bmi) or reference_bmi <= 0:
        raise ValueError(
            "Referans BKİ pozitif ve sonlu olmalı."
        )

    if not isfinite(patient.height_cm) or patient.height_cm <= 0:
        raise ValueError("Geçersiz boy değeri.")

    height_m = Decimal(str(patient.height_cm)) / 100

    bmi = Decimal(str(reference_bmi))

    return bmi * height_m ** 2


def calculate_adjusted_weight(
    actual_weight: float,
    reference_weight: Decimal,
    factor: float
) -> Decimal:
    """
    Düzeltilmiş ağırlık için matematiksel hesaplama.

    Katsayı klinik protokol tarafından belirlenmelidir.
    """

    if not isfinite(actual_weight) or actual_weight <= 0:
        raise ValueError("Geçersiz mevcut ağırlık.")

    if not reference_weight.is_finite() or reference_weight <= 0:
        raise ValueError("Geçersiz referans ağırlık.")

    if not isfinite(factor) or not 0 <= factor <= 1:
        raise ValueError(
            "Düzeltme katsayısı 0 ile 1 arasında olmalı."
        )

    actual = Decimal(str(actual_weight))
    correction = Decimal(str(factor))

    if actual < reference_weight:
        raise ValueError(
            "Mevcut ağırlık referans ağırlıktan düşük."
        )

    excess_weight = actual - reference_weight

    adjusted_weight = (
        reference_weight + correction * excess_weight
    )

    return adjusted_weight