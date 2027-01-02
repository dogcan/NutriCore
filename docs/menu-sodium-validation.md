# Hipertansiyon eğitim menüsü için doğrulama dosyası

**S56 · 2 Ocak 2027 · Dosya v1 · A4 dış incelemesi bekleniyor**

Bu dosya [NA-01, NA-02 ve NA-03](menu-rules.md#profil-kartları) kurallarının yazılıma aktarımını inceler. Tüm vakalar ve kişisel sınırlar kurgusaldır. Çıktı bir sodyum hesabıdır. Menünün klinik uygunluğu, besin yeterliliği, ilaçlarla etkileşimi ve tedavi etkisi değerlendirilmez.

**İnceleme malzemeleri** · [Sabit girdi ve beklenti tablosu](menu-sodium-validation.csv) · [Kaynak ve kapsam envanteri](menu-rules.md) · [İlk S1–S8 örnekleri](menu-sodium.md) · [Editör kullanımı](desktop.md#günlük-sodyum-denemesi)

## İnceleme sırası

1. [WHO 2012 yetişkin maddesi ve kapsam notlarını](https://www.ncbi.nlm.nih.gov/sites/books/NBK133292/) ve [standart tuz dönüşümünü](https://www.who.int/news-room/fact-sheets/detail/sodium-reduction) kontrol et. Genel referans ile vaka için girilen sınırı ayrı kaydet. Kapsam dışı bir durumda işlem durmalı.
2. CSV'nin ilk altı sütununu kullanarak son üç sütunu görmeden hesap yap. Ondalık ayırıcı nokta, sütun ayırıcı virgüldür. Boş miktar bilinmiyor demektir. Gerçek sıfır `0` ile yazılır.
3. Sonuçları satır kimliğiyle karşılaştır. İlk farkı yuvarlayarak kapatma. Girdiyi, beklenen ve gözlenen sonucu, farkın nedenini ve yeniden sınama kararını kaydet.
4. Aşağıdaki tarif ve editör adımlarını bir test profilinde tekrarla. Kişisel veri, gerçek vaka, gerçek katalog veya üretim yedeği kullanma. İnceleme sonucunu en alttaki alana yaz.

## Hesap ve karar sırası

Her satırda 45 yaşında kurgusal yetişkin, eşleşen vaka sürümü ve gün, onaylı kapsam, kaynaklı hedef ve tek besin varsayılır. HT06'da dış tuz, HT07'de besin sodyumu bilinmiyor. Birim, kapsam ve onay değişiklikleri ayrıca sınanır.

| Alan | Hesap veya giriş |
|---|---|
| `na_mg_100g`, `net_g` | 100 g başına mg × yenebilir net g / 100 |
| `dis_tuz_g`, `dis_na_mg` | Yalnız plan dışı standart tuz (g) × yaklaşık 400 mg/g. Kullanıcı 0 g girebilir. |
| `isaret`, `sinir_mg` | Günlük üst sınır pozitif olmalı. `<` eşitliği dışlar, `<=` eşitliği kabul eder. Tuz ve sınır girişlerinde en çok beş tam ve iki ondalık basamak kullanılır. |
| `toplam_mg` | Besin katkısı + dış katkı. İkisinden biri bilinmiyorsa boş kalır. |
| `karar` | `dur` arama başlamaz, `eksik` aday değerlendirilemez, `elenir` tam miktar koşulu karşılamaz, `gecer` verilen sayısal koşul sağlanır. |

Önce beyanlar doğrulanır. Dış katkı tek başına sınırı ihlal ediyorsa arama başlamaz. HT09 ve HT10'daki toplamlar elle kontrol içindir. Uygulama bu iki satırda aday üretmez. Diğer satırlarda arama üst sınırı, girilen günlük sınırdan dış katkı çıkarılarak bulunur. Aday sunulmadan önce besin ve dış katkı tekrar toplanıp özgün işaret ve sınırla karşılaştırılır. Karar ekrandaki yuvarlamadan önce verilir.

### Sabit beklentiler ve teknik sonuçlar

| Örnek | Beklenen ve gözlenen davranış |
|---|---|
| HT01–04 | 1.500 + 500 = 2.000 mg. Eşitlikte yalnız kapalı sınır geçer. 1.999,99 mg geçer ve 2.000,01 mg elenir. |
| HT05–07 | 0 g dış tuzla 1.999,99 mg geçer. Boş dış tuzda işlem durur. Eksik besin sodyumu eksik aday sayılır. |
| HT08–11 | Dış katkı 2.000 mg ise ≤ 2.000 koşulunda yalnız sıfır besin katkısı geçer. Açık eşitlik veya dış katkının sınırı aşması aramayı durdurur. 0,00001 mg ek katkı kapalı sınırı da aşar. |
| HT12 | 2.001 mg, kurgusal < 2.100 koşulunu geçer. NA-01 otomatik ikinci filtre olarak çalışmaz. |
| HT13–14 | 455 × 64 / 100 + 0,25 × 400 = 391,2 mg. Eşitliği yalnız kapalı sınır kabul eder. |
| HT15–16 | 0,99999 ve 1,00001 mg değerlerinin yalnız ilki < 1 mg koşulunu sağlar. |

[Otomatik karşılaştırma](../tests/test_menu_sodium.py) önce CSV'deki beklentiyi tam kesirlerle, dış katkı için 2.000 / 5 oranını kullanarak yeniden hesaplar. Ardından her satır için gerçek önizleme servisini çağırır. **16/16 sonuç eşleşti.** Yedi aday geçti, beş aday elendi, bir aday eksikti ve üç girişte arama durdu. Bu dağılım kurgusal sınamaya aittir. Kaynağın geçerliliğini veya menü başarısını ölçmez.

### Ek sınır taraması

2 Ocak'ta bellek içinde aşağıdaki kümelerin Kartezyen çarpımı ayrı bir teknik denemede sınandı. Her birleşimde tek besin ve tek öğün kullanıldı. Her iki yaşta aynı girişler tekrarlandı.

| Alan | Değerler |
|---|---|
| 100 g başına sodyum (mg) | bilinmiyor, 0, 1, 455, 1.500, 2.000 |
| Net g | 64, 99,999, 100, 100,001 |
| Dış tuz (g) | 0, 0,25, 1,25, 5 |
| Kurgusal sınır (mg/gün) | 1, 391,20, 2.000 |
| İşaret ve yaş | < ve ≤, 20 ve 120 tam yıl |

Toplam 6 × 4 × 4 × 3 × 2 × 2 = 1.152 birleşimin tamamı ayrı kesir hesabıyla eşleşti. Dış katkı nedeniyle 528 arama başlamadı. Geriye kalanlarda 104 aday eksikti, 212 aday sınırı ihlal etti, 308 aday geçti. Sunulan 308 adayda sayısal ihlal görülmedi. Bu sayım dış uzman incelemesi veya farklı vakalara genellenebilir bir başarı oranı sağlamaz. Tarama dışında 19 ve 121 yaş ile g olarak etiketlenmiş sodyum ayrı ayrı reddedildi.

## Tarif kontrolü

[Ders çorbası](../app/database/recipes.py) 1.650 g pişmiş verim ve altı eşit porsiyon içerir. [SR Legacy 2018-04](https://fdc.nal.usda.gov/download-datasets/) arşivinde `food_nutrient.csv` içinden 1093 kodlu sodyum satırları okundu. Tarifin kendi tuzu da bu satırlardan gelir. Dış tuz katsayısı tarif bileşenlerine uygulanmaz.

| FDC | Net g | Sodyum mg/100 g | Parti katkısı mg |
|---|---:|---:|---:|
| 172420 | 200 | 6 | 12 |
| 170000 | 100 | 4 | 4 |
| 170393 | 80 | 69 | 55,2 |
| 171413 | 20 | 2 | 0,4 |
| 173468 | 5 | 38.758 | 1.937,9 |
| 174158 | 1.500 | 2 | 30 |
| **Toplam** | | | **2.039,5** |

Bir porsiyon 2.039,5 / 6 = 4079/12 mg içerir. 1,25 g dış tuzdan 500 mg daha gelince tam toplam 10079/12 mg olur. [Masaüstü servis testi](../tests/test_desktop_menu.py) bu değerin < 839,92 mg koşulunda geçtiğini ve ≤ 839,91 mg koşulunda elendiğini doğruladı. Onaysız uygulama ve sınır değişikliğinden sonra eski seçim reddedildi. Geçici katalog ile danışan veritabanı bayt düzeyinde korundu.

## Kapsam ve editör kontrolleri

| Deneme | Beklenen sonuç | Kanıt |
|---|---|---|
| NA-03 kaynağı boş, ortasında kontrol karakteri var veya 160 karakteri aşıyor | İşlem durur. Kenar boşlukları çıkarıldıktan sonra 160 yazdırılabilir karakter kabul edilir. | [Bellek içi deneme](../tests/test_menu_sodium.py) ve [masaüstü servisi](../tests/test_desktop_menu.py) |
| Yaş 19 veya 121, kapsam, dışlama ya da standart tuz onayı yok | Arama başlamaz. 20–120 yaş sınırı uygulamaya aittir. | [Kapsam denemeleri](../tests/test_menu_sodium.py) |
| Başka danışan, eski sürüm, yanlış gün, eksik kaynak veya geçersiz işaret | Önizleme uygulanamaz. Birim g ile mg karıştırılamaz. | [Vaka ve birim kontrolleri](../tests/test_desktop_menu.py) |
| Çelişen açık ve kapalı koşullar, kilitli öğünün tek başına sınırı aşması | Çelişki açıklanır. Kilit veya sınır kaldırılmaz. | [Kesişim](../tests/test_menu_search.py) ve [kilitler](../tests/test_desktop_menu.py) |
| Bir gün eksik, bir gün sınırda veya başka güne ait beyan var | İlgili tarih belirtilir. Haftalık ortalama ile kabul yapılmaz. | [Hafta kontrolleri](../tests/test_desktop_menu.py) |
| İşaret veya kaynak değişir, uygulama iptal edilir veya geri alınır | Eski onay kalkar. Yalnız onaylanan öğünler aktarılır. Dış tuz ve sınır plan satırına dönüşmez. | [Edge denemeleri](../desktop/tests/menuGenerator.spec.ts) |

### Gerçek Python servisiyle editör denemesi

2 Ocak 2027'de Windows geliştirme derlemesi, Edge ve geçici v3 profili kullanıldı. Tarayıcıdaki istekler yerel Python servisine iletildi. Bu ayrı denemede her Python sürecinin SQLite bağlantıları geçici dizinle sınırlandı. Kurgusal günün her öğününde tek seçenek vardı.

| FDC | Net g | Sodyum mg/100 g | Katkı mg |
|---|---:|---:|---:|
| 172688 | 64 | 455 | 291,2 |
| 170287 | 100 | 5 | 5 |
| 173424 | 50 | 124 | 62 |

1. Dış tuz alanı boşken onay kapalı kaldı. 1,25 g girilince toplam 358,2 + 500 = 858,2 mg oldu.
2. Kurgusal < 858,20 mg koşulunda tek aday elendi. Uygulama düğmesi görünmedi. İşaret ≤ seçilince iki onay da sıfırlandı.
3. Yeniden onaylandıktan sonra aynı aday geçti. Uygulamayı iptal etmek boş taslağı korudu. Açık onayla üç satır eklendi. Geri alma üç satırı kaldırdı ve yineleme geri getirdi.
4. Geçici katalog ve danışan dosyalarının önceki ve sonraki içerikleri bayt düzeyinde eşleşti. Kurulu Tauri paketi bu denemeye dahil edilmedi.

### Yazılımı yeniden sınama

Windows'ta proje kökünde Python 3.13 ile [korumalı çalıştırıcıyı](../scripts/guarded_tests.py) kullan. İlk komut kaynakları ve bellek içi hesapları, ikincisi geçici SQLite üzerinde masaüstü servisini sınar. Üçüncü komut Edge'de arayüzü taklit edilmiş servis yanıtlarıyla sınar. Her komuttan sonra PowerShell'de `$LASTEXITCODE` sıfır olmalı.

```powershell
.\.venv\Scripts\python.exe -B scripts/guarded_tests.py tests/test_sources.py tests/test_menu_sodium.py tests/test_menu_search.py
.\.venv\Scripts\python.exe -B scripts/guarded_tests.py tests/test_desktop_menu.py -k "sodium or s56 or combined"
npm.cmd --prefix desktop test -- menuGenerator.spec.ts -g "sodium|combined"
```

## Bağımsız değerlendirme kaydı

Teknik kontrolleri 2 Ocak 2027'de Codex yürüttü. Dış değerlendirme henüz yapılmadı. İnceleyen kişi her satıra kendi bulgusunu kaydetmeli. Eksik inceleme otomatik kabul oluşturmaz.

| İnceleme | Değerlendiren ve tarih | Kanıt, fark ve düzeltme | Tekrar sonucu ve karar |
|---|---|---|---|
| NA-01 kaynak sürümü, düzeltmeler, hedef nüfus ve dışlamalar | — | — | Bekliyor |
| NA-02 standart tuz varsayımı ve çift sayım | — | — | Bekliyor |
| NA-03 kaynak, vaka sürümü, tarih ve onay zinciri | — | — | Bekliyor |
| HT01–16 ayrı hesapları ve tarif kontrolü | — | — | Bekliyor |
| Günlük ve haftalık editör, iptal ve geri alma | — | — | Bekliyor |

**A4 kararı açık.** Kurulu paket kabulü ve sodyum ile toplam KH'nin birlikte klinik değerlendirmesi bu dosyanın kapsamı dışındadır.
