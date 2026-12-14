from decimal import Decimal as D

from app.engine.circumferences import ratios


def classify_whtr(patient, measurements):
    """
    NICE NG246, Recommendation 1.9.14
    NutriCore uygulama sınırı: 20+
    """

    if patient.age < 20:
        return "age_outside_scope"

    _, ratio = ratios(patient, measurements)

    if ratio is None:
        return "missing_waist"

    kg = D(str(patient.weight_kg))
    height = D(str(patient.height_cm)) / 100

    if not kg.is_finite() or kg <= 0:
        raise ValueError("Geçersiz ağırlık")

    if kg >= 35 * height ** 2:
        return "bmi_outside_scope"

    if ratio < D("0.4"):
        return "below_range"

    if ratio < D("0.5"):
        return "healthy"

    if ratio < D("0.6"):
        return "increased"

    return "high"