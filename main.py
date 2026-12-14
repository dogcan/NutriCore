from app.models.patient import Patient
from app.engine.anthropometry import (
    calculate_bmi,
    classify_bmi
)


patient = Patient(
    age=45,
    gender="male",
    height_cm=175,
    weight_kg=95
)

bmi = calculate_bmi(patient)
classification = classify_bmi(patient)

print("=" * 45)
print("NUTRICORE v0.0.2")
print("Antropometrik Değerlendirme")
print("=" * 45)

print(f"Yaş: {patient.age}")
print(f"Cinsiyet: {patient.gender}")
print(f"Boy: {patient.height_cm} cm")
print(f"Ağırlık: {patient.weight_kg} kg")

print("-" * 45)

print(f"BKİ: {bmi:.2f} kg/m²")
print(f"Sınıflandırma: {classification}")

print("=" * 45)