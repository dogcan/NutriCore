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

from app.clinical.rules import RULES, print_rule
from app.services.sources import SOURCES


VERSION = "0.0.5"


def main():

    patient = Patient(
        age=45,
        gender="male",
        height_cm=175,
        weight_kg=95
    )

    bmi = calculate_bmi(patient)
    classification = classify_bmi(patient)

    print("=" * 60)
    print(f"NUTRICORE v{VERSION}")
    print("Clinical Nutrition Engine")
    print("=" * 60)

    print(f"Bilimsel kaynak sayısı: {len(SOURCES)}")
    print(f"Klinik kural sayısı: {len(RULES)}")

    print("-" * 60)

    print("HASTA BİLGİLERİ")
    print(f"Yaş: {patient.age}")
    print(f"Cinsiyet: {patient.gender}")
    print(f"Boy: {patient.height_cm} cm")
    print(f"Ağırlık: {patient.weight_kg} kg")

    print("-" * 60)

    print("ANTROPOMETRİK DEĞERLENDİRME")
    print(f"BKİ: {bmi:.2f} kg/m²")
    print(f"Sınıflandırma: {classification}")

    print("-" * 60)

    print("REFERANS AĞIRLIK DEĞERLENDİRMESİ")
    print(reference_text(patient))

    print("=" * 60)

    print("DÜZELTİLMİŞ AĞIRLIK SİMÜLASYONU")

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

    print("-" * 60)
    print("Matematiksel karşılaştırma amaçlıdır.")
    print("Klinik yöntem henüz seçilmedi.")
    print("=" * 60)

    while True:

        print("\nBİLİMSEL KAYNAK MENÜSÜ")
        print("[1] BKİ sınıflandırması")
        print("[2] Referans ağırlık")
        print("[3] Yoğun bakımda düzeltilmiş ağırlık")
        print("[4] Tüm kayıtlı kaynaklar")
        print("[0] Çıkış")

        choice = input("\nSeçiminiz: ").strip()

        if choice == "1":
            print_rule("adult_bmi_classification")

        elif choice == "2":
            print_rule("adult_reference_weight")

        elif choice == "3":
            print_rule("icu_adjusted_weight")

        elif choice == "4":

            for source in SOURCES.values():
                print("-" * 60)
                print(f"Kaynak: {source.title}")
                print(f"Yazar: {source.author}")
                print(f"Yıl: {source.year}")
                print(f"URL: {source.url}")

        elif choice == "0":
            print("NutriCore kapatılıyor...")
            break

        else:
            print("Geçersiz seçim. Tekrar deneyiniz.")


if __name__ == "__main__":
    main()