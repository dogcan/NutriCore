from app.engine.fluid import intake, reference, classroom, sweat, recorded_balance, restricted

EFSA = "https://doi.org/10.2903/j.efsa.2010.1459"
ESPEN = "https://www.espen.org/files/ESPEN-Guidelines/ESPEN_guideline_on_clincal_nutrition_and_hydration_in_geriatrics.pdf"
NATA = "https://pmc.ncbi.nlm.nih.gov/articles/PMC5634236/"


def show_fluid(case, ask, stress=False):
    print(case.name, "• Sıvı eğitimi • Oturumda saklanmaz. Bilinmeyen miktara 0 girme.")
    limited = restricted(case,stress)
    print("1 Günlük su kaydı   2 Yetişkin referansı   3 Bağımsız ders hesabı")
    print("4 Antrenman ter kaybı   5 Ölçülen 24 saatlik denge   6 Klinik notlar")
    if limited:
        print("Klinik kayıt veya belirsiz sıvı durumu nedeniyle 2–4 kapalı.")
    op = ask("Seçim (Enter geri)")
    if op in ("","0"):
        return
    if op=="1":
        drinks,total = intake(ask("İçme suyu mL"),ask("Diğer içeceklerdeki su mL"),
                              ask("Besinlerdeki su mL (içecekleri tekrar sayma)"))
        print(f"İçeceklerden {drinks:.2f} mL | Besinler dahil toplam {total:.2f} mL/gün")
        print(EFSA)
    elif op=="5":
        result = recorded_balance(ask("24 saatte kaydedilen tüm sıvı girişleri mL"),
                                  ask("Aynı dönemde idrar mL"),ask("Diğer ölçülen çıkışlar mL"))
        print(f"Ölçülen net fark {result:+.2f} mL/24 saat")
        print("Ölçülmeyen kayıplar hariç. Bu farktan sıvı açığı veya replasman dozu çıkarılmaz.")
    elif op=="6":
        print("Ateş, diyare veya kusma • Kayıpları ve elektrolitleri değerlendir. Sabit ek çarpan yok.")
        print("https://www.who.int/news-room/fact-sheets/detail/diarrhoeal-disease")
        print("Böbrek hastalığı veya diyaliz • İdrar miktarı tek başına sıvı hedefi belirlemez.")
        print("https://kdigo.org/wp-content/uploads/2017/05/KDIGO-BP-Volume-in-Dialysis-FINAL.pdf")
        print("Kalp yetmezliği veya ödem • Otomatik sıvı kısıtlaması yok. Klinik planı incele.")
        print("https://www.nice.org.uk/guidance/ng106/chapter/Recommendations")
    elif op in ("2","3","4"):
        if limited:
            print("Bu vaka için otomatik değerlendirme yapılmadı.")
            return
        if op=="2":
            if ask("Sağlıklı, gebelik/emzirme yok, ılıman ortam ve orta aktivite doğrulandı mı? e/h").lower()!="e":
                return
            total,drinks = reference(case.patient.age,case.patient.gender)
            print(f"EFSA • Besinler ve içecekler dahil toplam su için yeterli alım {total} mL/gün",EFSA)
            if drinks is not None:
                print(f"ESPEN • Klinik istisna yoksa en az {drinks} mL/gün içecek sunulması",ESPEN)
                print("İçecekler toplam suya dahildir. İki değeri toplama.")
        elif op=="3":
            print("Bağımsız örnek • NICE CG32 beslenme desteği, ağır hastalık ve yeniden beslenme riski hariç.")
            print("https://www.nice.org.uk/guidance/cg32/chapter/Recommendations")
            kind = ask("Önceden seçilen hesap ağırlığı • 1 Güncel  2 Referans  3 Düzeltilmiş")
            labels = {"1":"Güncel", "2":"Referans", "3":"Düzeltilmiş"}
            if kind not in labels:
                raise ValueError("Ağırlık türünü seç.")
            lo,hi,kcal = classroom(ask("Örnek hesap ağırlığı kg"),ask("Örnek enerji harcaması kcal/gün"))
            print(f"{labels[kind]} ağırlıkla 30–35 mL/kg • {lo:.2f}–{hi:.2f} mL/gün")
            print(f"Tarihsel ders yaklaşımı 1 mL/kcal • {kcal:.2f} mL/gün")
            print("https://www.ncbi.nlm.nih.gov/books/NBK234935/")
            print("Yöntemleri toplama. Ağırlık seçimi doğrulanmadı. Kişisel içme suyu veya IV hedefi değildir.")
        else:
            print("Aynı tartı ve benzer kuru kıyafetle, tek antrenman için gir.")
            loss,rate,change = sweat(ask("Önce kg"),ask("Sonra kg"),ask("Süre dakika"),
                                     ask("İçilen sıvı mL"),ask("Antrenman sırasında idrar mL"))
            print(f"Tahmini ter kaybı {loss:.2f} mL | Hız {rate:.2f} mL/saat")
            print(f"Net ağırlık değişimi {-change:+.2f}% • Tahmin doğrudan içilecek miktarı vermez.")
            print(NATA)
    else:
        raise ValueError("1–6 arasında seçim yap.")
