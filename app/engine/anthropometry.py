from app.models.patient import Patient


def calculate_bmi(patient: Patient) -> float:
    height_m = patient.height_cm / 100
    bmi = patient.weight_kg / (height_m ** 2)

    return bmi
def classify_bmi(patient: Patient) -> str:
    """
    CDC yetişkin BKİ sınıflandırması (20 yaş ve üzeri).
    https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html
    """

    if patient.age < 20:
        return "Yaşa ve cinsiyete özgü değerlendirme gerekli"

    bmi = calculate_bmi(patient)

    if bmi < 18.5:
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