# Bilimsel geliştirme standartları

NutriCore eğitim amaçlı karar desteğidir. Bağımsız klinik doğrulama yapılmadı. Tanı koyma, hastalığı dışlama veya kişiye otomatik tedavi önerme.

## v0.9.0 sonrası kayıt doğrulaması

Kurgusal vakalar ve geçici SQLite dosyalarıyla yapılan testler, geçmiş planın katalog değişikliğinden etkilenmemesini, porsiyon hassasiyetini, kısmi ve eksik katkıları, gerçek sıfırı ve rapor koşullarının eşleşmesini kapsar. Güncel katalogla yeniden hesaplama yalnız açık seçimle yapılır. Tarihsel hedefler kayıt günündeki varsayımları yansıtır. Güncel klinik uygunluk yeniden değerlendirilmelidir. Yeni klinik eşik veya tanı kuralı eklenmedi. Bu yazılım kontrolleri bağımsız klinik doğrulama sağlamaz.

## Yetişkin BKİ sınır kontrolü · 29 Aralık 2026

[CDC Adult BMI Categories](https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html), 19 Mart 2024, “BMI categories for adults 20 and older” tablosu yeniden kontrol edildi. Kütle kg, boy m ve BKİ kg/m² cinsindedir. 20 yaşından itibaren sınıf alt sınırları 18,5, 25, 30, 35 ve 40 değerlerini içerir. Referans aralığı 18,5 ≤ BKİ < 25 olarak ele alınır. 19 yaş örneğine yetişkin tablosu uygulanmaz.

[Bağımsız aritmetik karşılaştırma](tests/test_bmi_reference.py) 160, 176 ve 200 cm için her sınırın tam üzerini ve kütlenin 0,0001 kg altını ve üstünü kesirlerle hesaplar. Toplam 45 kurgusal girdide masaüstü yanıtının BKİ değerini, ağırlık aralığını ve sınıfını kontrol eder. Bu fark yazılım hassasiyetini sınar. Ölçüm cihazı hassasiyeti varsayımı değildir. Klinik sınıflama kodu değiştirilmedi. BKİ bir tarama ölçüsüdür. Bu denetim tanı veya bağımsız klinik doğrulama sağlamaz.

## Kural kabulü

2 Ocak 2027 · [Otomatik menü kural ve kaynak envanteri](docs/menu-rules.md) aramada kullanılan eğitim koşullarını ve ayrı değerlendirme modüllerini gösterir. [Hipertansiyon doğrulama dosyası](docs/menu-sodium-validation.md) yazılım denetimini ve bağımsız inceleme için bekleyen kararları kaydeder. Yeni klinik eşik eklenmedi.

- Her klinik eşik, risk uyarısı ve denklem için kaynak, sürüm, sayfa veya tablo, DOI/PMID ya da URL, kontrol tarihi, hedef nüfus, dışlamalar, birim ve karşılaştırma işaretini kaydet. Düzeltme yayınlarını kontrol et. Kaynaksız klinik eşik ekleme.
- Konuya göre WHO, EFSA, ESPEN, ASPEN, ADA, KDIGO, NICE, TEMD, TÜBER, USDA, FAO/INFOODS, EuroFIR, ACSM, IOC ve ISSN yayınlarına öncelik ver. PubMed üzerinden özgün çalışmaya ve Cochrane derlemelerine başvur.
- Ölçüm, kullanıcı beyanı, kaynakta bildirilen değer, hesap, tahmin ve varsayımı ayır. Kapsam dışı veya belirsiz girdilerde yorumun niçin durduğunu açıkla. Eşik kontrolünü yuvarlamadan yap.
- Ders profilleri ve goals.py içindeki uygulama sınırları evrensel klinik kurallar değildir. Kişinin hedefleri ve makro aralıkları değiştirilebilir olmalı. Tercihler, alerji, intolerans, bütçe, mutfak imkânı, yaşam ve kültür menü tasarımında ayrıca değerlendirilmeli. Mevcut serbest metin anamnezi otomatik alerjen kontrolü sağlamaz.

## Besin ve reçete hesabı

[USDA FoodData Central, Foundation Foods](https://fdc.nal.usda.gov/Foundation_Foods_Documentation/) porsiyon hesabında 100 g değerini porsiyon gramıyla çarpıp 100’e böler. `tests/test_daily_reference.py` bu işlemi kurgusal değerlerle ve kesir aritmetiğiyle kontrol eder. Ters dönüşümde de pozitif ve sonlu ağırlık aranması NutriCore veri doğrulama kuralıdır. Eksik satır varsa bilinen katkı tam toplam sayılmaz.

29 Aralık 2026’da [bağımsız kesir hesabı](tests/test_daily_reference.py) ile üç kurgusal satırda bilinmeyen, gerçek sıfır ve pozitif enerji miktarlarının 27 birleşimi karşılaştırıldı. Gram ve kesirli porsiyon yolları aynı sonucu üretmelidir. Eksik katkı varsa bilinen ara toplam korunur. Tam günlük enerji bulunmadığında veya toplam sıfırken öğün payı üretilmez. Bu test besin veri tabanındaki değerlerin doğruluğunu değerlendirmez.

- Kaynak sürümünü, besin kimliğini, çiğ veya pişmiş durumunu ve yenilebilir net gramı koru. 100 g değerini net gramla çarpıp 100'e böl. Toplam karbonhidratı kullanılabilir karbonhidrat yerine geçirme.
- Sıfır, iz miktar ve bilinmeyen ayrı anlamlar taşır. Hiç veri yoksa sonucu bilinmiyor göster. Kısmi veride bilinen katkıyı ve eksik satırları belirt. Örneğin iki satırdan yalnız birinde veri varsa satır kapsamı %50 olur. Bu oran kütleyi veya doğruluğu ölçmez.
- [Pişirme yönteminde](docs/cooking.md) katsayıyı bir kez uygula. Kod 0 tam korunma varsayımı, ? belirsiz işlem anlamına gelir. Üç FDC kaydının işlem grupları eğitim amaçlı eşleştirmelerdir.
- [Kütle dengesi](docs/balance.md) süzme ve katı kaybı olmayan tek porsiyonla sınırlıdır. Üç desteklenen yağ kaydında kalan miktar girilir. Diğer yağların tümü tüketilmiş varsayılır. Son kütleyi ölç, buharlaşmayı tahmin olarak göster.

## 15 Aralık 2026 tarihli örnek kaynak denetimi

- [GLIM 2025 güncellemesi](https://pubmed.ncbi.nlm.nih.gov/40223699/) ile weight_history.review karşılaştırıldı. İstemsiz kayıpta altı ay içinde %5'i, daha uzun aralıkta %10'u aşma koşulu kullanılıyor. Kod tek bileşeni inceliyor. Tam değerlendirme ve tanı kapsam dışında.
- [EWGSOP2 düzeltmesi](https://academic.oup.com/ageing/article/48/4/601/5488778) kadın ASMI sınırını 5,5 kg/m² olarak düzeltiyor. composition.compare_ewgsop bu değeri kullanıyor. 65 yaş ve üzeri kapsamı ve ASMI için DXA seçimi proje sınırlamalarıdır.
- [USDA Release 6](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/retn/retn06.pdf) içinde 3456 kodunun kök sebzelerde haşlama suyunun kullanıldığı işleme karşılık geldiği kontrol edildi. Bu kontrol tek tek besin eşleştirmelerini doğrulamaz.

## Ayrı doğrulama kayıtları

Yazılım testinde sınırın altı, eşitlik, üstü, eksik girdi, birim ve tekrar hesaplama davranışını denetle. Bilimsel incelemede bağımsız örnek hesapla ve kaynak tablosuyla karşılaştır. Uyuşmazlıkları, değerlendireni ve tarihi kaydet.

## v0.3.1.1 kaynak karşılaştırması · 15 Aralık 2026

Denetim kodun tablolara ve denklemlere aktarımını kapsar. Klinik geçerlilik, farklı toplumlarda bireysel hata ve hastaya uygunluk için ayrı değerlendirme gerekir.

| Alan | Kontrol ve kapsam |
|---|---|
| Mifflin–St Jeor | [Özgün makale](https://pubmed.ncbi.nlm.nih.gov/2305711/) ile iki cinsiyet için sadeleştirilmiş form ve örneklem yaşları karşılaştırıldı. |
| Harris–Benedict | [1984 revizyonu](https://pubmed.ncbi.nlm.nih.gov/6741850/) için katsayılar [karşılaştırma tablosundan](https://pmc.ncbi.nlm.nih.gov/articles/PMC9967803/) denetlendi. |
| WHO ve Schofield | [1985 pratik tablo](https://www.fao.org/4/aa040e/aa040e06.htm) ve [FAO enerji raporu](https://www.fao.org/4/y5686e/y5686e07.htm) ayrı veri kümeleri olarak denetlendi. |
| Henry–Oxford | [SACN tabloları](https://assets.publishing.service.gov.uk/government/uploads/system/uploads/attachment_data/file/339317/SACN_Dietary_Reference_Values_for_Energy.pdf#page=107) ile iki cinsiyet ve üç yetişkin yaş dilimi için kg ve metre katsayıları karşılaştırıldı. |
| Cunningham | [1980](https://pubmed.ncbi.nlm.nih.gov/7435418/) LBM, [1991](https://pubmed.ncbi.nlm.nih.gov/1957828/) FFM kullanır. İkinci özetin işaret belirsizliği için [yayımlanmış denklem tablosu](https://pmc.ncbi.nlm.nih.gov/articles/PMC11176742/) kontrol edildi. |
| Su ve sodyum | [EFSA](https://www.efsa.europa.eu/sites/default/files/2017_09_DRVs_summary_report.pdf#page=20) toplam su ve [ESPEN](https://www.espen.org/files/ESPEN-Guidelines/ESPEN_guideline_on_clincal_nutrition_and_hydration_in_geriatrics.pdf#page=26) ileri yaş içecek miktarı ayrı tutuldu. [WHO](https://www.who.int/news-room/fact-sheets/detail/sodium-reduction) sodyum sınırı ve tuz dönüşümü kontrol edildi. |
| Mineraller | [Health Canada tabloları 1–3](https://www.canada.ca/en/health-canada/services/food-nutrition/healthy-eating/dietary-reference-intakes/tables/reference-values-elements.html) ile yedi öge karşılaştırıldı. Testlerde yetişkin, gebelik ve emzirme profilleri ayrı. Magnezyum UL hesabı gıda dışı alımla sınırlı. |
| Makrolar | [AMDR 19+](https://www.canada.ca/en/health-canada/services/food-nutrition/healthy-eating/dietary-reference-intakes/tables/reference-values-macronutrients.html) ve [TÜBER 2022 tablo 8.2](https://hsgm.saglik.gov.tr/depo/birimler/saglikli-beslenme-ve-hareketli-hayat-db/Dokumanlar/Rehberler/Turkiye_Beslenme_Rehber_TUBER_2022_min.pdf#page=194) aralıkları karşılaştırıldı. TÜBER’de incelenen tablo işçilere yöneliktir. |
| Protein | [EFSA](https://www.efsa.europa.eu/en/press/news/120209), [PROT-AGE](https://pubmed.ncbi.nlm.nih.gov/23867520/), [ISSN](https://pubmed.ncbi.nlm.nih.gov/28642676/), [KDIGO](https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf), [KDOQI 3.0.3](https://doi.org/10.1053/j.ajkd.2020.05.006) ve [ESPEN/UEG](https://onlinelibrary.wiley.com/doi/full/10.1002/ueg2.12280) için profil aralıkları incelendi. Ağırlık türü ayrıca doğrulanmalı. |
| Korunma | [USDA Release 6](https://www.ars.usda.gov/ARSUserFiles/80400525/Data/retn/retn06.pdf) tablosunda 17 işlem × 13 öge karşılaştırıldı. 221 katsayıda fark bulunmadı. Toplam folat için toplam sütunu kullanıldı. Malzeme gruplarının uygunluğu ayrıca kontrol edilmeli. |

### Sınırlar

- Yaşın tam yıl olarak girildiği projede 30 ve 60 yaş bir sonraki dilime alınır. 1985 tablosundaki >60 gösterimi ile bu uygulama seçimi farklıdır. Bu sürüm yaş sınırlarını değiştirmedi.
- [Bakanlık rehberinin](https://hsgm.saglik.gov.tr/depo/Yayinlarimiz/Rehberler/Toplu_Beslenme_Sistemleri_Rehberi.pdf) erişilebilen metni 174. sayfada bitti. Ek 6 sayfa 365, 384, 386 ve 387’deki on kartın net miktarları bu denetimde bağımsız doğrulanamadı. Üretim öncesi özgün tabloyla karşılaştırılmalı.

## KBH modülü · 15 Aralık 2026

[Kaynak ve kapsam tablosu](docs/kidney.md) enerji, protein ve sodyum karşılaştırmalarını belgeler. Hesap ağırlığı elle doğrulanır. KDOQI düzeltme kaydı incelendi, tam metni bağımsız doğrulanamadı. Tablo 5 ile ağırlık türetilmez. Klinik doğrulama yapılmadı.

## Diyabet · 15 Aralık 2026

[ADA 2027 bölüm 5, tablo 5.2, öneri 5.24 (B)](https://doi.org/10.2337/dc27-S005) ile [ADA 2026 öneri 5.24](https://pmc.ncbi.nlm.nih.gov/articles/PMC12690188/) lif ölçütü karşılaştırıldı. Denetim sırasında bu ölçütü değiştiren bir düzeltme saptanmadı. [Kapsam ve hesap](docs/diabetes.md) yalnız kurgusal yetişkin eğitim örnekleri içindir. Klinik doğrulama yapılmadı.

### KH sayımı · 15 Aralık 2026

[CDC Carb Counting](https://www.cdc.gov/diabetes/healthy-eating/carb-counting-manage-blood-sugar.html) öğün planlamasında yaklaşık 15 g KH/değişim kullanır. [ADA etiket okuma rehberi](https://diabetes.org/food-nutrition/reading-food-labels/making-sense-food-labels) toplam KH alanını açıklar. USDA toplam KH değerinden lif tekrar çıkarılmaz. Planlanan gram / 15 ile bulunan sonuç eğitim amaçlıdır. Yetişkin diyabet modülünün kapsam ve dışlamaları geçerlidir.

[UCSF Diabetes Teaching Center](https://diabetesteachingcenter.ucsf.edu/content/programming-your-pump) İ/K ve İDF alanlarının birimleri, [CDC glukoz izlemi](https://www.cdc.gov/diabetes/diabetes-testing/monitoring-blood-sugar.html) öğün çevresindeki ölçüm bağlamı için kullanıldı. İnsülin doz algoritması, glukoz hedefi ve tedavi yorumu eklenmedi. Klinik doğrulama yapılmadı.

### İnsülin ünitesi alıştırması

15 Aralık 2026 tarihinde [UCSF Diabetes Teaching Center, Calculating Insulin Dose](https://diabetesteachingcenter.ucsf.edu/about-diabetes/type-2-diabetes/use-insulin-type-2-diabetes/calculating-insulin-dose) içindeki karbonhidrat bileşeni ve 500 kuralı bölümleri kontrol edildi. [ADA/EASD 2026 yetişkin Tip 1 uzlaşı raporu](https://doi.org/10.2337/dci26-0122) pompa ve otomatik insülin iletimi ayrımı için incelendi. Bu bölümleri değiştiren düzeltme saptanmadı. 500 kuralı eğitim amaçlı yaklaşık tahmindir. Kişisel tedaviye uygunluğu doğrulanmadı.

- Yalnız diyabet modülündeki kurgusal yetişkin örneklerinde uygulanır. [Kapsam dışı yöntemler ve koşullar](docs/diabetes.md#insülin-ünitesi-alıştırması) eğitim yazılımının tasarım sınırlarıdır.
- Yaklaşık İ/K (g/ünite) = 500 / bildirilen 24 saatlik toplam ünite. Bu değer öğün hesabına aktarılmaz.
- Teorik öğün KH bileşeni (ünite) = planlanan toplam KH (g) / o öğün için elle girilen doğrulanmış İ/K (g/ünite). Tüm girdiler pozitif ve KH tam olmalı. Cihaz doz adımı uygulanmaz. Üç ondalık yalnız ekran gösterimidir.
- Hesaplanabilen bileşenler toplamı bildirilen günlük toplama eşit veya daha büyükse sonuç gizlenir. Bu bir örnek tutarlılığı kontrolüdür. Altında kalan sonuçlar güvenli kabul edilemez. Aktif insülin, glukoz eğilimi, düzeltme ve bazal gereksinim modellenmez.

## Menü 40 · 15 Aralık 2026

[Klinik kaynak ve kapsam kaydı](docs/profiles.md) birimleri, karşılaştırma işaretlerini, nüfusu ve dışlamaları tanımlar. WHO, AHA, USDA ve NHLBI çevrimiçi sayfaları, NICE CG61 ve NG246 ile 2024 MASLD rehberinin ilgili bölümleri kontrol edildi. [MASLD düzeltme kaydı](https://doi.org/10.1159/000541386) bulundu. Düzeltmenin tam metni bağımsız doğrulanmadı. Yazılım eğitim amaçlıdır.

## 0.7.0 · Biyokimyasal değerlendirme

15 Aralık 2026 · [MedlinePlus referans aralıkları](https://medlineplus.gov/lab-tests/how-to-understand-your-lab-results/) ve [uygulama kapsamı](docs/laboratory.md). Sayısal eşikler kurgusal rapora aittir. Tek taraflı ve açık sınırlar yuvarlamasız karşılaştırılır. Farkın klinik önemi yorumlanmaz.

## 0.8.0 · Gelişmiş sporcu beslenmesi

15 Aralık 2026 · [Antrenman günü kaynakları ve kapsamı](docs/sports.md). Murray ve Rosenbloom 2018 Tablo 3, DOI 10.1093/nutrit/nuy001 ve ISSN 2017 görüş 2, PMID 28642676. Sağlıklı yetişkin örnekleriyle sınırlı. Karşılaştırma iki uç dahil ve yuvarlama öncesidir.

## 0.9.0 · Akıllı menü optimizasyonu

15 Aralık 2026 · [Porsiyon arama yöntemi ve sınırlar](docs/optimization.md). Yalnız kullanıcı girdileri ve mevcut besin değerleri kullanılır. Eşit ağırlıklı göreli kare hata matematiksel seçim ölçütüdür. Klinik başarı veya güvenlik göstergesi olarak yorumlanamaz.

## Tarihli ölçüm gösterimi

[Danışan takibi](docs/followup.md) her görüşmenin boy ve ağırlığıyla mevcut bmi_decimal ve composition.calculate hesaplarını kullanır. Hesaplanmış değerler ile girilen ölçümler ayrı etiketlenir. Masaüstünde sayılar yalnız gösterimde yuvarlanır. Eksik ölçüm sıfıra çevrilmez. Görüşmeler arasındaki çizgiler ek ölçüm, klinik değişim kararı veya karşılaştırılabilirlik güvencesi sağlamaz. Yeni eşik eklenmedi. Testler kurgusal ölçümlerin taşınması ve hesap tutarlılığı ile sınırlıdır.
