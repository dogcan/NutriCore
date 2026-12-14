"""Display helpers for menu 21. No new clinical targets."""
from decimal import Decimal as D
from app.engine.circumferences import ratios
from app.engine.adjusted_weight import calculate_reference_weight, calculate_adjusted_weight
from app.engine.composition import calculate
from app.services.composition_view import report as composition_report

FLUID = {"clear":"Ödem ve asit bildirilmedi", "edema":"Ödem bildirildi",
         "ascites":"Asit bildirildi", "unknown":"Bilinmiyor"}
TERMS = {"FM":"Yağ kütlesi", "FFM":"Yağsız kütle", "BFP":"Vücut yağ oranı",
         "FMI":"Yağ kütle indeksi", "FFMI":"Yağsız kütle indeksi",
         "SMM":"İskelet kası kütlesi", "ASM":"Ekstremite kas kütlesi",
         "ASMI":"Ekstremite kas kütlesi indeksi", "TBW":"Toplam vücut suyu",
         "PhA":"Faz açısı"}


def measurements(case):
    if not case.suitable or case.clinical.fluid!="clear":
        print("Oranlar için ölçüm uygunluğu ve sıvı durumu kontrol edilmeli.")
        return
    for label,v in zip(("Bel/kalça","Bel/boy"),ratios(case.patient,case.measures)):
        if v is not None:
            print(f"{label} oranı {v:.2f}")


def composition(case):
    if not case.composition:
        print("Ölçüm yok • Menü 6")
        return
    for line in composition_report(case.patient,case.composition).splitlines()[1:]:
        parts = line.split(maxsplit=1)
        if len(parts)==2 and parts[0] in TERMS and parts[1][0].isdigit():
            print(f"{TERMS[parts[0]]} ({parts[0]})  {parts[1]}")
        elif not (line.startswith("ASMI karşılaştırması yok") and case.patient.age<65):
            print(line)


def comparison(case, grams):
    p = case.patient
    kg = D(str(p.weight_kg))
    ref = D(str(calculate_reference_weight(patient=p,reference_bmi=25)))
    rows = [("Güncel ağırlık",kg),("BKİ 25 referansı",ref)]
    if kg>ref:
        adj = calculate_adjusted_weight(p.weight_kg,ref,0.25)
        rows.append(("Düzeltilmiş (%25)",D(str(adj))))
    if case.composition and case.composition.fluid=="clear":
        ffm = calculate(p,case.composition).get("FFM")
        if ffm:
            rows.append(("Yağsız kütle",D(str(ffm))))
    print("\nPROTEİN KARŞILAŞTIRMASI  •  Aynı protein miktarı, farklı hesap ağırlıkları")
    for title,w in rows:
        print(f"{title:<21} {w:>7.2f} kg  |  {grams/w:.2f} g/kg/gün")
    print("Referans ve düzeltme eğitim varsayımlarıdır. Manuel aralık yalnız güncel kilo ile karşılaştırılır.")


def missing(case,pref):
    m = case.measures
    checks = [(not case.nutrition.allergies,"Alerji bilgisi • Menü 7"),
              (not case.previous,"Geçmiş ağırlık • Menü 5"),
              (not case.composition,"Vücut kompozisyonu • Menü 6"),
              (case.composition and not case.composition.device,"Ölçüm cihazı • Menü 6"),
              (m.waist_cm is None,"Bel ölçümü • Menü 4"),
              (m.hip_cm is None,"Kalça ölçümü • Menü 4"),
              (not case.suitable,"Çevre ölçümü uygunluğu • Menü 4"),
              (case.clinical.fluid=="unknown","Sıvı durumu • Menü 8"),
              (not pref or not pref.protein,"Bağımsız protein aralığı • Menü 21 (isteğe bağlı)")]
    print("\nEKSİK BİLGİLER")
    items = [label for flag,label in checks if flag]
    for label in items:
        print("•",label)
    if not items:
        print("Kontrol edilen alanlar dolu.")
    print("Kapsam • Biyokimyasal sonuçlar bu sürümde değerlendirilmiyor.")
