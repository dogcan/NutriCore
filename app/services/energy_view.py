from decimal import Decimal, InvalidOperation
from app.engine.anthropometry import bmi_decimal
from app.engine.energy import weight_scenario, compare, pal_total, positive
from app.services.sources import SOURCES


def read(label):
    text = input(label + " (Enter geç): ").strip().replace(",", ".")
    if not text:
        return None
    if len(text)>12 or not text.replace(".", "", 1).isdigit():
        raise ValueError("Sayıyı birimsiz gir.")
    return positive(Decimal(text))


def energy_menu(c):
    p = c.patient
    print(f"\nENERJİ | {c.name} | {p.age} yaş | {p.weight_kg} kg | {p.height_cm} cm")
    print("BMR: bazal • REE: dinlenme • TEE: toplam • tüm sonuçlar kcal/gün")
    print("1 Genel yetişkin örneği (gebelik, emzirme ve akut durum yok)")
    print("2 Sporcu karşılaştırması   3 Klinik / özel durum   0 Geri")
    mode = input("Bağlam: ").strip()
    if mode not in ("1","2","3"):
        return
    if mode=="3":
        print("Klinik protokol otomatik seçilmez. Ölçüm veya elle girilen kcal/kg senaryosu.")
    if c.clinical.diagnoses:
        print("Tanı notu var. Notlar otomatik yorumlanmaz. Genel profil uygunluğunu kontrol et.")
    if mode=="2":
        print("Sporcu denklemleri bireyde sapabilir. Branşa göre hedef veya PAL seçilmez.")
    try:
        measured = read("İndirekt kalorimetri ile ölçülmüş REE, kcal/gün")
        if measured is not None:
            print(f"Ölçülmüş REE {measured} kcal/gün | Bu ekranda geçerli, çarpan uygulanmaz.")
        if mode=="3":
            if measured is None and c.clinical.fluid=="clear":
                rate = read("Ders senaryosu için katsayı (kcal/kg/gün, mevcut ağırlık)")
                if rate is not None:
                    print(f"Simülasyon: {rate} × {p.weight_kg} kg = {weight_scenario(rate, p.weight_kg):.2f} kcal/gün")
                    print("Katsayının ve ağırlık türünün uygunluğu doğrulanmadı. Hedef atanmadı.")
            elif c.clinical.fluid!="clear":
                print("Sıvı etkisi dışlanmadı. Ağırlık üzerinden hesap yapılmadı.")
            print(SOURCES["pmi24"].url)
            return
        if c.clinical.fluid != "clear":
            print("Sıvı etkisi belirsiz veya mevcut. Otomatik tahmin yapılmadı.")
            return
        if bmi_decimal(p) >= 30:
            print("BKİ ≥30: Bireysel tahmin hatası yüksek olabilir. PAL sonucu yalnızca senaryodur.")
        lean = read("Ayrı LBM ölçümü, kg (SMM girme)")
        rows,notes = compare(c,lean)
        for row in rows:
            print(f"{row.kind} | {row.name} | {row.kcal:.2f} kcal/gün [{row.source}]")
            print("   ",row.formula)
            if row.kind=="REE" and measured is not None:
                print(f"    Tahmin − ölçüm: {row.kcal-measured:+.2f} kcal/gün")
        for note in notes:
            print("•",note)
        if mode=="1" and not c.clinical.diagnoses and any(r.name=="Schofield" for r in rows):
            print("FAO PAL • 1,40–1,69 hafif | 1,70–1,99 orta | 2,00–2,40 yüksek")
            pal = read("Schofield BMR için isteğe bağlı PAL")
            if pal is not None:
                print(f"TEE = Schofield BMR × {pal} → {pal_total(c,pal):.2f} kcal/gün")
        print("Karşılaştırma amaçlıdır. Ortalama, otomatik kalori hedefi veya stres çarpanı yok.")
        if input("Kaynakları göster? e/h: ").strip().lower()=="e":
            for key in dict.fromkeys([r.source for r in rows]+["athletes23","fao04"]):
                src=SOURCES[key]
                print(key,src.title,src.url)
    except (ValueError,InvalidOperation) as error:
        print("Girdiyi kontrol et:",error)
