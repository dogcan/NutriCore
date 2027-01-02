# Otomatik menünün bilimsel kuralları ve kaynakları

**S55 · 2 Ocak 2027 · Envanter v1**

Teknik inceleme ve kaynak karşılaştırması Codex tarafından yapıldı. Bağımsız klinik değerlendirici atanmadı. Tablolardaki kontrol tarihi ve inceleme durumu tüm satırlar için geçerlidir.

Bu envanter günlük ve haftalık otomatik aramanın kullandığı besin verilerini, kullanıcı hedeflerini ve iki eğitim profilini kapsar. Bir adayın aramadan geçmesi yalnızca girilen koşulları karşıladığını gösterir. NutriCore tanı koymaz, vaka bilgilerinden hastalık seçmez veya tedavi hedefi atamaz.

## Kaynak kaydı

Bağlantı adları [Python kaynak kaydındaki](../app/references.py) anahtarlardır. Bir web sayfasının kontrol tarihi ile besin veri kümesinin sürümü ayrı tutulur.

| Anahtar ve yayın | İncelenen yer | Kullanım ve sınır |
|---|---|---|
| [who_sodium_guideline](https://www.ncbi.nlm.nih.gov/sites/books/NBK133292/) · WHO, *Guideline: Sodium Intake for Adults and Children*, 2012, ISBN 9789241504836 | Recommendations, ilk yetişkin maddesi ve Remarks, ilk iki madde | NA-01 genel referansı ve kapsamı. NA-03 kişisel girdisini belirlemez. |
| [who_sodium](https://www.who.int/news-room/fact-sheets/detail/sodium-reduction) · WHO, *Sodium reduction*, 11 Mayıs 2026 | Sodium and salt converter | NA-02, standart tuz için yaklaşık eşdeğerlik. İkame ürünlere uygulanmaz. |
| [ada27_nutrition](https://doi.org/10.2337/dc27-S005) · ADA, *Standards of Care in Diabetes—2027*, bölüm 5, Diabetes Care 50, S95–S143, [PMID 43183009](https://pubmed.ncbi.nlm.nih.gov/43183009/) | Tablo 5.1, öneriler 5.9 ve 5.12 | KH-01, bireysel planlama ilkesi. Yazılımda günlük veya öğünlük gram sınırı bu metinden türetilmez. |
| [cdc_carb_count](https://www.cdc.gov/diabetes/healthy-eating/carb-counting-manage-blood-sugar.html) · CDC, *Carb Counting*, Mayıs 2024 | How are carbs measured? | KH-02, toplam karbonhidrat gramı. Değişim sayısı aramaya girmez. |
| [usda_foundation](https://fdc.nal.usda.gov/Foundation_Foods_Documentation/) · USDA FoodData Central, *Foundation Foods Documentation*, 2 Ocak 2027 erişimi | Carbohydrate by difference açıklaması ve porsiyon formülü N = V × W / 100 | VERİ-01 ve KH-02 için yöntem. Yerel SR Legacy satırlarına Foundation Foods değerleri aktarılmaz. |
| [usda_sr](https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip) · USDA FoodData Central, SR Legacy, Nisan 2018 | [Sürüm listesi](https://fdc.nal.usda.gov/download-datasets/), yerel arşivde nutrient.csv ve food_nutrient.csv | VERİ-01, NA-03, KH-02. Kaynak sürümü, FDC numarası ve hazırlanma biçimi birlikte izlenir. |

**Düzeltme taraması.** WHO [yayın kaydı](https://www.who.int/publications/i/item/9789241504836), kapsam metni ve güncel bilgi sayfası ile ADA [bölüm kaydı](https://diabetesjournals.org/care/article/50/Supplement_1/S95/173034/5-Facilitating-Positive-Health-Behaviors-and-Well) ve PubMed karşılaştırıldı. WHO ISBN ve ADA DOI ile yapılan düzeltme aramasında yukarıdaki maddeleri değiştiren kayıt bulunmadı. CDC ve USDA çevrimiçi metinlerinde kullanılan tanımlar kontrol edildi. USDA'nın Kasım 2026 CSV düzeltmesi Foundation Foods satırına ait. SR Legacy listesi Nisan 2018 sürümünü gösteriyor. Tarama tüm olası düzeltmeleri dışlamaz. Tek tek gıda değerleri laboratuvarda doğrulanmadı.

## Aramanın ortak kuralları

| Kimlik ve dayanak | Girdi ve hesap | Karar, eksiklik ve örnek kanıt |
|---|---|---|
| VERİ-01 v1 · USDA, [katalog](../app/database/usda.py) ve [bağımsız tekrar hesabı](../app/services/menu_preview.py) | Yenebilir net g × 100 g'daki değer / 100. Tarif için tam parti katkısı × seçilen gram / pişmiş verim veya × porsiyon / parti porsiyon sayısı. | Birim uyuşmazsa işlem durur. Gerçek sıfır korunur. Zorunlu öge eksikse aday elenir. Kilitli satırda zorunlu eksik varsa kilit çözülmez. [HT07–08 ve tarif](menu-sodium-validation.md). |
| HEDEF-01 v1 · Kullanıcı girdisi, [günlük hedefler](../app/services/desktop_menu.py) ve [öğün sınırları](../app/services/menu_limits.py) | Enerji kcal, protein, toplam KH ve yağ g. Pozitif günlük tek değer veya iki ucu dahil aralık. Öğünde girilen alt ve üst uçlar dahil, sıfır mümkün. | Her dört öge tam olmalı. Zorunlu günlük tek değer eşitlik ister. Diğer günlük hedefler kullanıcı sırasıyla aralığa mutlak uzaklığı belirler. Ortak günlük hedefi tarihli hedef değiştirebilir. [Öncelik testleri](../tests/test_desktop_menu.py). |
| KURAL-01 v1 · [Aralık kesişimi](../app/engine/menu_search.py) | Aynı öge, birim ve dönem için en büyük alt ve en küçük üst sınır. Eşit uçta açık koşul korunur. | Birimler farklıysa veya kesişim boşsa işlem durur. X ≥ 8 ile X < 8 çatışır. [S6 ve sınır testleri](../tests/test_menu_search.py). |
| KURAL-02 v1 · [Katalog incelemesi](../app/engine/menu_catalog.py) ve [onay](../app/services/desktop_menu.py) | Kullanıcı izinleri, dışlamalar, doğrudan besinler, tek düzeyli tarif bileşenleri ve sürümler. Tarih, hedef ve içerik seçimde yeniden okunur. | Dışlanan ya da kaynağı belirsiz bileşen adayı eler. Boşalan öğün atlanmaz. Tercih, çeşitlilik ve bütçe bir ihlali geçerli kılamaz. [Dışlama ve eski onay testleri](../tests/test_menu_preview.py). |

**Öge eşlemesi.** SR Legacy kimliği, eski öge numarası ve uygulamadaki kod aşağıda birlikte yer alır. [Otomatik kontrol](../tests/test_sources.py) birimleri doğrudan yerel arşivden okur.

| FDC öge kimliği | Eski numara | Kod | Birim | Rol |
|---|---|---|---|---|
| 1008 | 208 | energy | kcal | Gün ve öğün |
| 1003 | 203 | protein | g | Gün ve öğün |
| 1004 | 204 | fat | g | Gün ve öğün |
| 1005 | 205 | carb_total | g | Gün, öğün ve Tip 2 örneği |
| 1079 | 291 | fiber | g | Ayrı alan. Toplam KH'den tekrar çıkarılmaz. |
| 1093 | 307 | na | mg | Sodyum örneğinde günlük toplam |

## Profil kartları

Masaüstü profil denemeleri güncel v3 vaka sürümüyle eşleşen, 20–120 tam yaşındaki kurgusal yetişkinlerle sınırlı. Gebelik, emzirme ve akut hastalık dışarıda tutulur. Yaş kayıttan alınır. Diğer kapsam bilgileri, öğün eşleşmesi ve hedefin dayanağı kullanıcı beyanıdır. Her tarih için ayrı hedef ve kaynak gerekir. Kaynak metninde baş ve son boşluklar ayrıldıktan sonra 1–160 yazdırılabilir karakter aranır. Yazılım belgeyi veya beyan sahibini doğrulayamaz.

| Kimlik ve durum | Kaynak, girdi ve işlem | Durma kararı ve kontrol |
|---|---|---|
| NA-01 v1 · Bilgi | WHO 2012 yetişkin referansı toplam sodyum < 2 g/gün, yani < 2.000 mg/gün. WHO bu maddede ≥16 yaşı ele alır, hipertansiyon varlığı şartı koymaz. | Referans otomatik aramaya konmaz. Hedef verilmezse NA-03 durur. [HT12](menu-sodium-validation.csv) genel referansın gizli bir filtreye dönüşmediğini sınar. |
| NA-02 v1 · Eğitim hesabı | WHO 2026 eşdeğerliğiyle yalnız dışarıdan eklenen standart tuz (g/gün) × 400 mg/g. [Dönüşüm](../app/engine/minerals.py) ve [son kontrol](../app/services/menu_sodium.py). | Boş beyan, ikame tuz veya tarifteki tuzdan ayrıştırılamayan katkı kabul edilmez. Açık 0 g geçerli. HT05–11. |
| NA-03 v1 · Kullanıcının bağlayıcı koşulu | [Kurgusal beyan](../app/clinical/menu_sodium.py), vaka, sürüm, plan tarihi, kaynak, onay ve pozitif üst sınır (mg/gün). Besin sodyumu + NA-02 katkısı, seçilen < veya ≤ ile sınanır. Arama anahtarı `ht:food-na`. | Hedef, kaynak, işaret veya kapsam eksikse işlem durur. Dış katkı üst sınırı tek başına ihlal ediyorsa arama başlamaz. [HT01–16 ve editör denetimi](menu-sodium-validation.md). |
| KH-01 v1 · Kapsam | ADA 2027 bireyselleştirme ilkesi. Tip 2 örneği, kaynak, tarih, öğün adı, sırası, saati ve kullanıcı onayı. | Eşleşme veya kapsam yoksa durur. [K8, H4](menu-carbs.md). |
| KH-02 v1 · Öge | USDA ve CDC. Yalnız `carb_total` g. Farkla hesaplanan toplam lif içerir. | Eksik toplam kullanılabilir KH ile doldurulmaz. Farklı birim reddedilir. [K2–K4](menu-carbs.md). |
| KH-03 v1 · Bilgi | [Öğün payı](../app/services/menu_carbs.py) = 100 × öğün toplam KH / adayın gün toplam KH. Payda hedeften alınmaz. | Sıfır toplamda pay tanımsız. Öğün toplamı ile gün toplamı uyuşmazsa durur. Paylar eleme yapmaz. [K1, K6, K7](menu-carbs.md). |
| KH-04 v1 · Kullanıcının bağlayıcı koşulu | Her gün zorunlu toplam KH hedefi ve her öğünde en az bir alt veya üst sınır, g. Ortak ve tarihli öğün sınırları kesişir. Uçlar dahil. | Boş kesişim veya eksik sınır aramayı durdurur. [K4–K5, H1–H3](menu-carbs.md). |
| BİR-01 v1 · Birleşik eğitim denemesi | NA-02–03 ve KH-01–04 aynı aday ve tarih için ayrı kaynaklar ve ortak ek onayla çalışır. Her iki profilin dışlamaları geçerlidir. | Tek gün başarısızsa kısmi hafta verilmez. Bir günlük ihlali haftalık ortalama gidermez. [B1–B4 ve haftalık testler](../tests/test_desktop_menu.py). A5 dış incelemesi açık. |

**Sodyum için ek dışlamalar.** WHO, hastalık veya ilaç nedeniyle hiponatremi ya da akut su tutulumu riski ve hekim gözetiminde diyet gereksinimi olan grupları kapsam dışında bırakır. WHO metninde gebelik ve emzirme kapsanır. NutriCore bu durumları ayrıca dışlar. Beslenme riski, tuz kaybı ve özel sodyum gereksinimi de bu denemenin dışındadır. [Kapsam onayları](../desktop/src/MenuSodium.tsx) gerçek sağlık durumunu belirlemez.

## Otomatik seçime aktarılmayan kurallar

| Alan | Mevcut kayıt | Eksik kanıt veya karar |
|---|---|---|
| Hipertansiyon ve metabolik sendrom plan raporu | [Profil incelemesi](../app/clinical/plan_profiles.py) | Raporun açık sınırı, [gramaj optimizasyonunun](../app/engine/optimization.py) kapalı sınırı ve NA-03 farklı girdiler kullanır. Birbirlerinin yerine geçmezler. |
| Kalp damar, MASLD, İBS, ağırlık yönetimi ve metabolik sendrom | [Kaynak ve kapsam tablosu](profiles.md) | Her profil için üretim girdileri, eksik veri kararları ve bağımsız örnekler ayrıca incelenmeli. |
| Böbrek, Tip 1, ilaçlar, lif referansı, spor ve laboratuvar | [Böbrek](kidney.md), [diyabet](diabetes.md), [spor](sports.md), [laboratuvar](laboratory.md) | Bu modüller aramaya kendiliğinden eşik sağlamaz. Tanı, ilaç dozu ve otomatik tedavi kapsam dışında. |
| Çölyak, PKOS, gut, alerjen ve çapraz temas | [Araştırma sırası](automatic-menu.md#profil-araştırma-sırası-önerisi) | Doğrulanmış üretim kartı ve ürün kanıtı yok. FDC dışlaması alerjen güvencesi sağlamaz. |

Bir kart değişirse sürümünü, dayanağını, etkilenen örnekleri ve yeniden test sonucunu birlikte kaydet. [S56 dosyası](menu-sodium-validation.md) dış inceleme kararına ayrılan alanları içerir. Arşivdeki eski planlara yeni beyan veya hedef eklenmez.
