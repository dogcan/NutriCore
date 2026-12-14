from app.models.patient import Patient

from app.engine.anthropometry import (
    calculate_bmi,
    classify_bmi
)

from app.engine.weight_reference import reference_text

from app.engine.adjusted_weight import (
    calculate_reference_weight,
    calculate_adjusted_weight
)


# HASTA BİLGİLERİ
patient = Patient(
    age=45,
    gender="male",
    height_cm=175,
    weight_kg=95
)


# ANTROPOMETRİK HESAPLAMALAR
bmi = calculate_bmi(patient)
classification = classify_bmi(patient)


# PROGRAM BAŞLIĞI
print("=" * 50)
print("NUTRICORE v0.0.4")
print("Clinical Nutrition Engine")
print("=" * 50)


# HASTA BİLGİLERİ
print("HASTA BİLGİLERİ")
print(f"Yaş: {patient.age}")
print(f"Cinsiyet: {patient.gender}")
print(f"Boy: {patient.height_cm} cm")
print(f"Ağırlık: {patient.weight_kg} kg")

print("-" * 50)


# BKİ DEĞERLENDİRMESİ
print("ANTROPOMETRİK DEĞERLENDİRME")
print(f"BKİ: {bmi:.2f} kg/m²")
print(f"Sınıflandırma: {classification}")

print("-" * 50)


# REFERANS AĞIRLIK
print("REFERANS AĞIRLIK DEĞERLENDİRMESİ")
print(reference_text(patient))

print("=" * 50)


# DÜZELTİLMİŞ AĞIRLIK
print("DÜZELTİLMİŞ AĞIRLIK SİMÜLASYONU")
print("-" * 50)

if patient.age >= 20:

    reference_weight = calculate_reference_weight(
        patient=patient,
        reference_bmi=25
    )

    print(f"Referans ağırlık: {reference_weight:.2f} kg")

    if patient.weight_kg >= reference_weight:

        for factor in [0.20, 0.25, 0.33, 0.40]:

            adjusted = calculate_adjusted_weight(
                actual_weight=patient.weight_kg,
                reference_weight=reference_weight,
                factor=factor
            )

            print(
                f"%{factor * 100:.0f} düzeltme: "
                f"{adjusted:.2f} kg"
            )

    else:
        print("Fazla ağırlık düzeltmesi uygulanmadı.")

else:
    print("Yetişkin hesaplaması uygulanamaz.")


# BİLGİLENDİRME
print("-" * 50)
print("Matematiksel karşılaştırma amaçlıdır.")
print("Klinik yöntem henüz seçilmedi.")
print("=" * 50)