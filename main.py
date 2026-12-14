from app.models.patient import Patient

from app.engine.anthropometry import (
    calculate_bmi,
    classify_bmi
)

from app.engine.weight_reference import reference_text


patient = Patient(
    age=45,
    gender="male",
    height_cm=175,
    weight_kg=95
)

bmi = calculate_bmi(patient)
classification = classify_bmi(patient)

print("=" * 50)
print("NUTRICORE v0.0.3")
print("Clinical Nutrition Engine")
print("=" * 50)

print("HASTA BİLGİLERİ")
print(f"Yaş: {patient.age}")
print(f"Cinsiyet: {patient.gender}")
print(f"Boy: {patient.height_cm} cm")
print(f"Ağırlık: {patient.weight_kg} kg")

print("-" * 50)

print("ANTROPOMETRİK DEĞERLENDİRME")
print(f"BKİ: {bmi:.2f} kg/m²")
print(f"Sınıflandırma: {classification}")

print("-" * 50)

print("REFERANS AĞIRLIK DEĞERLENDİRMESİ")
print(reference_text(patient))

print("=" * 50)