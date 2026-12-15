from app.engine.macros import PROFILES, number
from app.engine.protein import GUIDES, compare_protein, energy_shares, current_weight, guide_for
from app.services.sources import SOURCES

WEIGHTS = {"1":"güncel","2":"referans","3":"düzeltilmiş","4":"kuru"}


def span(values):
    return "–".join(format(x.normalize(),"f") for x in values)


def show_protein(case, ask):
    print("18 Protein • Kurgusal eğitim örneği. Tanı çıkarılmaz, sonuç kaydedilmez.")
    print("1 Bağımsız örnek   2 Aktif vakanın güncel kilosu   3 Klinik kapsam notları")
    mode = ask("Seçim (Enter geri)")
    if mode in ("","0"):
        return
    if mode == "3":
        print("Kritik hastada evre, organ desteği ve ölçüm koşulları değerlendirilir. Otomatik hedef yok.")
        print(SOURCES["espen_icu_2023"].url)
        print("Obezite tek başına düzeltilmiş ağırlık seçtirmez. Profil 6 yalnızca belirtilen alt gruptur.")
        print(GUIDES["6"][3])
        return
    if mode not in ("1","2"):
        raise ValueError("Geçersiz seçim.")
    active = mode=="2"
    if active:
        kg = current_weight(case)
        if ask("Sağlıklı yetişkin, gebelik/emzirme ve beslenme riski yok, güncel kilo uygun mu? e/h").lower()!="e":
            return
        kind = "1"
    else:
        kind = ask("Hesap ağırlığı • 1 Güncel  2 Referans  3 Düzeltilmiş  4 Kuru")
        if kind not in WEIGHTS:
            raise ValueError("Ağırlık türü seç.")
        kg = number(ask("Önceden belirlenmiş hesap ağırlığı (kg)"))
    print(WEIGHTS[kind],kg,"kg • Kilo türü otomatik dönüştürülmez.")
    energy = number(ask("Örnek enerji (kcal/gün)"))
    print("1 Ders   2 TÜBER   3 AMDR   4 Özel makro sınırları")
    key = ask("Makro profili")
    if key=="4":
        bounds = tuple(ask(label+" alt üst (%)").split() for label in ("KH","Protein","Yağ"))
        if any(len(pair)!=2 for pair in bounds):
            raise ValueError("Her aralık için iki sayı gir.")
    elif key in PROFILES:
        bounds = PROFILES[key][1]
    else:
        raise ValueError("Geçersiz makro profili.")
    print("0 Manuel g/kg aralığı")
    options = {"1","2","3"} if active else set(GUIDES)
    for k,(name,low,high,_) in GUIDES.items():
        if k in options:
            print(k,name,low+("–"+high if high else ""),"g/kg/gün")
    selected = ask("Protein profili")
    if selected=="0":
        values = ask("Alt üst g/kg (ör. 1,2 1,5)").split()
        if len(values)!=2:
            raise ValueError("İki değer gir.")
        low,high = values
    elif selected in options:
        name, low, high, url = guide_for(selected, kind, case.patient.age if active else None)
        print(name, url)
        if ask("Kapsam ve hesap ağırlığı kaynakla doğrulandı mı? e/h").lower()!="e":
            return
    else:
        raise ValueError("Bu senaryoda profil kullanılamıyor.")
    r = compare_protein(kg,energy,bounds,low,high)
    print("Makro aralığı",span(r.macro),"g/gün")
    if r.reference:
        g = r.grams[0]
        status = "altında" if g<r.macro[0] else "üstünde" if g>r.macro[1] else "içinde"
        print(f"Tek referans {g.normalize():f} g/gün • makro aralığının {status}. Üst sınır değildir.")
    else:
        print("Ağırlığa göre",span(r.grams),"g/gün")
        if r.overlap:
            a,b = energy_shares(r.overlap, energy)
            print("Ortak aralık",span(r.overlap),"g/gün")
            print(f"Protein enerji payı yaklaşık %{a:.2f}–{b:.2f}")
        else:
            print("Ortak aralık yok. Enerjiyi, ağırlık türünü ve makro sınırlarını yeniden değerlendir.")
    print("Matematiksel karşılaştırma. Klinik uygunluk veya güvenli üst sınır göstermez.")
