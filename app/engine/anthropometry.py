from decimal import Decimal

from app.models.patient import Patient


def bmi_decimal(patient: Patient) -> Decimal:
    """Use decimal measurements for comparisons before display rounding."""
    height_m = Decimal(str(patient.height_cm)) / 100
    return Decimal(str(patient.weight_kg)) / height_m ** 2


def calculate_bmi(patient: Patient) -> float:
    return float(bmi_decimal(patient))


def classify_bmi(patient: Patient) -> str:
    """
    CDC yetişkin BKİ sınıflandırması (20 yaş ve üzeri).
    Kaynak: cdc_bmi
    """

    if patient.age < 20:
        return "Yaşa ve cinsiyete özgü değerlendirme gerekli"

    bmi = bmi_decimal(patient)

    if bmi < Decimal("18.5"):
        return "Zayıf"

    elif bmi < 25:
        return "Normal"

    elif bmi < 30:
        return "Hafif kilolu"

    elif bmi < 35:
        return "I. derece obezite"

    elif bmi < 40:
        return "II. derece obezite"

    else:
        return "III. derece obezite"