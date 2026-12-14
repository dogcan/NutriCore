from dataclasses import dataclass
from decimal import Decimal
from math import isfinite

from app.models.patient import Patient


@dataclass(frozen=True)
class WeightRange:
    minimum_kg: Decimal
    upper_exclusive_kg: Decimal

    def contains(self, kg: float) -> bool:
        return (
            self.minimum_kg
            <= Decimal(str(kg))
            < self.upper_exclusive_kg
        )


def adult_weight_range(patient: Patient) -> WeightRange | None:
    """
    CDC Adult BMI Categories, 20+
    https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html
    """

    if patient.age < 20:
        return None

    if not all(
        isfinite(x) and x > 0
        for x in (patient.height_cm, patient.weight_kg)
    ):
        raise ValueError(
            "Boy ve ağırlık sonlu ve pozitif olmalı."
        )

    height_m = Decimal(str(patient.height_cm)) / 100

    return WeightRange(
        Decimal("18.5") * height_m ** 2,
        25 * height_m ** 2
    )


def reference_text(patient: Patient) -> str:
    limits = adult_weight_range(patient)

    if limits is None:
        return "20 yaş altında CDC yetişkin aralığı uygulanmaz."

    status = (
        "içinde"
        if limits.contains(patient.weight_kg)
        else "dışında"
    )

    return (
        f"CDC 20+ | 18,5 ≤ BKİ < 25\n"
        f"{limits.minimum_kg.normalize():f} ≤ ağırlık (kg) < "
        f"{limits.upper_exclusive_kg.normalize():f}\n"
        f"Mevcut ağırlık bu aralığın {status}.\n"
        "Kişisel ağırlık hedefi belirlenmedi."
    )