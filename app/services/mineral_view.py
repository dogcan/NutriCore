from app.engine.fluid import restricted
from app.engine.minerals import references, assess, salt_equivalent, sodium_equivalent, target_status

DRI = "https://www.canada.ca/en/health-canada/services/food-nutrition/healthy-eating/dietary-reference-intakes/tables/reference-values-elements.html"
WHO = "https://www.who.int/news-room/fact-sheets/detail/sodium-reduction"


def show_minerals(case,ask,stress=False):
    print(case.name,"• Eğitim • mg/gün • Kan sonucu girme. Veriler kaydedilmez.")
    print("1 DRI tablosu   2 Günlük alım kontrolü   3 Tuz dönüşümü   4 Tanımlı hedef kontrolü   5 Klinik notlar")
    op = ask("Seçim (Enter geri)")
    if op in ("","0"):
        return
    if op=="3":
        print(WHO)
        way = ask("1 Sodyum → tuz   2 Tuz → sodyum")
        if way=="1":
            print(f"Yaklaşık {salt_equivalent(ask('Sodyum mg')):.3f} g tuz eşdeğeri")
        elif way=="2":
            print(f"Yaklaşık {sodium_equivalent(ask('Tuz g')):.2f} mg sodyum")
        else:
            raise ValueError("1 veya 2 seç.")
        return
    if op=="5":
        print("KBH ve diyalizde potasyum ve fosfor için otomatik kısıtlama yok. Klinik ekip, laboratuvar seyri ve tedaviyi birlikte değerlendirir.")
        print("KDOQI https://doi.org/10.1053/j.ajkd.2020.05.006")
        print("KDIGO https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf")
        print("DRI",DRI, "WHO",WHO)
        print("https://ods.od.nih.gov/factsheets/Magnesium-HealthProfessional/")
        return
    p = case.patient
    if op=="4":
        print("Önceden belirlenmiş eğitim aralığı. Sistem klinik hedef seçmez.")
        names = [r.name for r in references(30,"male")]
        print("  ".join(f"{i} {name}" for i,name in enumerate(names,1)))
        key = ask("Mineral")
        if key not in tuple("1234567"):
            raise ValueError("1–7 arasında seç.")
        status = target_status(ask("Alım mg/gün"),ask("Alt sınır dahil"),ask("Üst sınır dahil"))
        print(names[int(key)-1],"girilen hedefin",status)
        return
    if op not in ("1","2"):
        raise ValueError("1–5 arasında seç.")
    if restricted(case,stress):
        print("Klinik kayıt veya belirsiz sıvı durumu nedeniyle genel DRI karşılaştırması kapalı.")
        return
    print("Sağlıklı yetişkinler için ABD/Kanada referansları",DRI)
    stage = "adult"
    if p.gender=="female":
        stage = {"1":"adult","2":"pregnant","3":"lactating"}.get(ask("1 Genel   2 Gebelik   3 Emzirme"))
    refs = references(p.age,p.gender,stage)
    print(f"{p.age} yaş • {p.gender} • {stage} • AI yeterli alım, RDA önerilen alım, UL tolere edilebilir üst sınır")
    print("Magnezyum UL yalnız takviye/ilaç kaynaklarına uygulanır. — işareti sınırsız alım anlamına gelmez.")
    print("WHO sodyum önerisi <2000 mg/gün",WHO)
    print("Tek günlük veri eksiklik veya toksisite tanısı koydurmaz. Referansın üstü otomatik olarak aşırı alım sayılmaz.")
    for ref in refs:
        print(f"{ref.name:<12} {ref.kind:<3} {ref.amount:>4} mg/gün | UL {ref.ul or '—'}")
    if op=="2":
        print("Besin ve takviyeler dahil toplamları gir. Bilinmeyeni Enter ile atla.")
        for ref in refs:
            raw = ask(ref.name+" mg/gün")
            if not raw:
                continue
            extra = None
            if ref.name=="Magnezyum":
                extra = ask("Toplam içindeki takviye/ilaç magnezyumu mg (yoksa 0, bilinmiyorsa Enter)") or None
            print(ref.name," • ".join(assess(ref,raw,extra)))
