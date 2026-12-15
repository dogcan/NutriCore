from decimal import Decimal
from app.models.patient import Patient
from app.engine.anthropometry import calculate_bmi, classify_bmi
from app.engine.weight_reference import reference_text
from app.engine.adjusted_weight import calculate_reference_weight, calculate_adjusted_weight
from app.engine.circumferences import Circumferences, ratios
from app.clinical.whtr import classify_whtr
from app.clinical.waist import compare_waist
from app.clinical.rules import RULES, get_rule_source
from app.services.rule_view import print_rule
from app.services.sources import SOURCES

from app.services.history_demo import demo

from app.services.composition_view import menu as composition_menu

VERSION = "0.3.1"
LABELS = {
    "below": "Eşiğin altında",
    "at_or_above": "Eşiğe eşit veya üzerinde",
    "age_outside_scope": "Yaş kapsam dışında",
    "unknown_sex": "Cinsiyet bilgisi uygun değil",
    "missing_waist": "Bel ölçümü eksik",
    "missing_hip": "Kalça ölçümü eksik",
    "bmi_outside_scope": "BKİ ≥35, sınıflandırılmadı",
    "below_range": "0,40 altında, sınıflandırılmadı",
    "healthy": "Sağlıklı santral yağlanma aralığı",
    "increased": "Artmış santral yağlanma",
    "high": "Yüksek santral yağlanma",
}


def circumference_report(patient, measurements, *, applicable=False):
    if not applicable:
        return "Ölçüm uygunluğu doğrulanmadı. Çevre ölçümleri yorumlanmadı."
    whr, whtr = ratios(patient, measurements)
    wc_status, whr_status = compare_waist(patient, measurements)
    rows = [
        ("waist_tr", measurements.waist_cm, wc_status),
        ("whr", whr, whr_status),
        ("whtr", whtr, classify_whtr(patient, measurements)),
    ]
    lines = []
    for key, value, status in rows:
        source = get_rule_source(key)
        if value is None:
            text = "—"
        elif key == "waist_tr":
            text = f"{value} cm"
        else:
            text = f"{value:.3f}".replace(".", ",")
        lines.append(f"{RULES[key].name} | {text} | {LABELS[status]} [{source.author}]")
    for label, value in [
        ("Kalça", measurements.hip_cm), ("Boyun", measurements.neck_cm),
        ("Üst orta kol", measurements.arm_cm), ("Baldır", measurements.calf_cm)
    ]:
        if value is not None:
            lines.append(f"{label} | {value} cm")
    return "\n".join(lines)


def show_menu(patient):
    # 4 numaralı eski kaynak listesini koru.
    options = dict(zip("123567", [
        "adult_bmi_classification", "adult_reference_weight", "icu_adjusted_weight",
        "waist_tr", "whr", "whtr"
    ]))
    while True:
        print("\nBİLİMSEL KAYNAKLAR")
        for number in "1234567":
            name = "Tüm kaynaklar" if number == "4" else RULES[options[number]].name
            print(f"[{number}] {name}")
        print("[8] Ağırlık geçmişi ve GLIM kaynağı")
        print("[9] Vücut kompozisyonu ve kas gücü")
        choice = input("[0] Çıkış\nSeçiminiz: ").strip()
        if choice == "0":
            return
        if choice == "9":
            composition_menu()
        elif choice == "8":
            demo(patient)
        elif choice == "4":
            for source in SOURCES.values():
                print(source.author, source.year, source.title, source.url)
        elif choice in options:
            print_rule(options[choice])
        else:
            print("Geçersiz seçim.")


def main():
    patient = Patient(age=45, gender="male", height_cm=175, weight_kg=95)
    measurements = Circumferences(waist_cm=103, hip_cm=107)
    print(f"NutriCore v{VERSION} | Eğitim vakası | {len(SOURCES)} kaynak, {len(RULES)} kural")
    print(patient.age, "yaş |", patient.gender, "|", patient.height_cm, "cm |", patient.weight_kg, "kg")
    print(f"BKİ: {calculate_bmi(patient):.2f} kg/m² | {classify_bmi(patient)}")
    print(reference_text(patient))
    print("\nÇEVRE ÖLÇÜMLERİ")
    # Yalnızca bu kurgusal vaka için ölçümler uygun kabul edildi.
    print(circumference_report(patient, measurements, applicable=True))
    if patient.age >= 20:
        ref = calculate_reference_weight(patient=patient, reference_bmi=25)
        print(f"\nMatematiksel simülasyon | BKİ 25 karşılığı {ref:.2f} kg")
        if Decimal(str(patient.weight_kg)) >= ref:
            for factor in [0.20, 0.25, 0.33, 0.40]:
                kg = calculate_adjusted_weight(patient.weight_kg, ref, factor)
                print(f"%{factor * 100:.0f} düzeltme: {kg:.2f} kg")
        else:
            print("Fazla ağırlık düzeltmesi uygulanmadı.")
        print("Klinik yöntem seçilmedi.")
    show_menu(patient)


if __name__ == "__main__":
    main()
