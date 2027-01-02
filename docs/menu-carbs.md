# Otomatik menü · Tip 2 eğitim örneğinde toplam karbonhidrat

31 Aralık 2026 · S35 · A0 kaynak ve yazılım incelemesi. Kurgusal eğitim örnekleriyle sınırlıdır. Bağımsız uzman değerlendirmesi bekleniyor.

## Kaynak ve kapsam envanteri

| Kural ve sürüm | Kaynak ve dayanak | Denemede kullanım |
|---|---|---|
| KH-01 v1 · Hedef | ADA, Standards of Care in Diabetes, bölüm 5, Meal Planning, [2027](https://doi.org/10.2337/dc27-S005), [2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC12690188/). Makro dağılımı bireysel değerlendirme gerektirir. | Tanıdan, enerjiden veya sabit bir yüzdeden gram türetilmez. Günlük toplam KH hedefi ve öğün sınırları kaynağı belirtilen kullanıcı girdileridir. |
| KH-02 v1 · Öge ve birim | [USDA FoodData Central](https://fdc.nal.usda.gov/Foundation_Foods_Documentation/), karbonhidratın farkla hesabı ve lifin kapsamı. [CDC Carb Counting](https://www.cdc.gov/diabetes/healthy-eating/carb-counting-manage-blood-sugar.html), 14 Mayıs 2024, How are carbs measured? | Yalnız toplam KH, gram. Lif yeniden çıkarılmaz. Kullanılabilir KH, değişim sayısı ve başka birim kabul edilmez. |
| KH-03 v1 · Pay | [Diyabet modülü](diabetes.md) ile ortak matematiksel tanım. Öğünün toplam KH gramı × 100 / günün toplam KH gramı. | Payın paydası gerçekleşen aday toplamıdır. Günlük hedef veya enerji payı kullanılmaz. Pay yalnız bilgidir. Yüzdeye göre eleme yapılmaz. |
| KH-04 v1 · Aralık | NutriCore arama sözleşmesi. Günlük hedef ve her öğünün alt veya üst sınırlarından en az biri açıkça girilir. | Gram sınırları dahildir. Günlük tek değer eşitlik ister. Sınırlar kullanıcı tarafından seçilir. Bunlar ADA veya CDC eşikleri değildir. |

Kontrol tarihi 31 Aralık 2026. [2027 yayın kaydı](https://pubmed.ncbi.nlm.nih.gov/43183009/) ve ilgili bölümün erişilebilen metni 2026 ile karşılaştırıldı. Taranan kayıtlarda bu ilkeyi değiştiren bir düzeltme bulunmadı. Tüm düzeltmelerin yokluğu doğrulanmadı. USDA açıklaması öge tanımı için kullanıldı. Yerel SR Legacy 2018-04 arşivinde 1005 (205) farkla hesaplanan karbonhidrat, 1079 (291) toplam liftir. [Aktarım](../app/database/usda.py) bunları ayrı kodlara eşler. Her iki alanın birimi gramdır. Katalogdaki tek tek miktarların laboratuvar doğruluğu incelenmedi.

**Kapsam.** Kayıtlı v3 vakasının 20–120 tam yaşındaki kurgusal yetişkin örneği ve doğrulanmış Tip 2 senaryosu gerekir. Gebelik, emzirme ve akut hastalık kapsam dışıdır. Bunlar yazılımın eğitim sınırlarıdır. Kullanıcı plan gününü, öğünleri, hedefleri ve kaynağı birlikte onaylar. Kimlik, sürüm veya tarih uyuşmazsa deneme durur. Kaynak ve kapsam beyana dayanır. Besin seçimi, tedavi uygunluğu, glukoz yanıtı veya insülin dozu hakkında klinik yorum üretilmez. Lif referansı, ilaçlar ve diğer profiller aramaya eklenmez.

## Uygulamadan önce belirlenen kurgusal örnekler

| Örnek | Girdi | Beklenti |
|---|---|---|
| K1 | Üç öğünde 0, 10 ve 30 g. Günlük 35–45 g | Toplam 40 g. Paylar %0, %25, %75. Sıfır bilinen katkıdır. |
| K2 | Öğünde toplam 10 g, lif 3 g ve kullanılabilir KH 6 g | Hesaba 10 g girer. |
| K3 | İki öğünde 10 g ve bilinmeyen toplam KH | Aday elenir. Kullanılabilir KH ile boşluk doldurulmaz. |
| K4 | Öğün üst sınırı 10 g. 9,9999, 10 ve 10,0001 g | İlk ikisi geçer. Üçüncüsü elenir. mg etiketli girdi reddedilir. |
| K5 | İki öğünde en az 8 ve 13 g. Günlük en çok 20 g | Arama öncesi 21 > 20 açıklanır. Kilitli 11 g satır 10 g üst sınırını ihlal ederse kilit korunur. |
| K6 | Üç öğünde 1, 1 ve 1 g | Her pay tam 100/3. Gösterim yuvarlaması seçimi etkilemez. |
| K7 | Toplam KH sıfır | Pay tanımsızdır. Günlük aramada pozitif zorunlu hedefi karşılayamaz. |
| K8 | Kaynak veya plan günü değişir. Kaynak boş kalır ya da ikinci profil eklenir. | Eski önizleme uygulanamaz. Eksik kaynakta veya desteklenmeyen birleşimde arama başlamaz. |

## S36 · Yedi günlük kurgusal deneme

31 Aralık 2026. KH-01–04 ve yetişkin kapsamı her güne ayrı uygulanır. Yeni klinik eşik veya denklem yoktur. Haftalık ortalama, tek bir günün veya öğünün sınır ihlalini gidermez. Ortak öğün sınırları tüm hafta geçerlidir. Tarihe özel ek sınırla ortak sınırın kesişimi alınır. Günlük toplam hedefinde ise mevcut tarihli hedef, ortak günlük hedefin yerini alır. Bu seçimler arama kurallarıdır.

Uygulama öncesi kurgusal beklentiler

| Örnek | Girdi | Beklenti |
|---|---|---|
| H1 | Ortak 8–15 g ve son gün 10–20 g | Son gün 10–15 g. 10 g ve 15 g kabul edilir. 9,9999 g elenir. |
| H2 | İki öğünde 10 ve 30 g, ertesi gün 20 ve 30 g | İlk öğün payları %25 ve %40. Her tarihin paydası kendi toplamıdır. |
| H3 | Son günün tek seçeneği 10 g ve sınırı en çok 9,9999 g | Son gün belirtilir. Kısmi hafta veya alışveriş listesi üretilmez. |
| H4 | Yalnız bir günün kaynağı, kilitli öğün sınırı veya vaka sürümü değişir | Eski seçim diğer günlere de uygulanamaz. Yenileme, alım hesabı ve kayıt yeniden denetlenir. |
| H5 | Haftayı sakla, ardından arşivden aç | Günlük karşılaştırma hedefleri korunur. Kurgusal profil, öğün sınırları ve kaynak aktarılmaz. |

## Birleşik denetim örnekleri

**S57–S60 · 2 Ocak 2027** · [KH-01–04, NA-02–03 ve BİR-01 v1](menu-rules.md#profil-kartları) · [Editör ekranları](desktop.md#menü-seçim-gerekçeleri)

Bu örnekler hesap ve karar denetimi içindir. Tüm sınırlar kurgusaldır. Beslenme yeterliliği veya kişisel tedavi hedefi değerlendirilmez. Kaynak, kapsam, tarih, öğün sırası ve iki beyanın onayı için [B1–B4](automatic-menu.md#1-ocak-2027--s37-aynı-adayda-sodyum-ve-toplam-kh) geçerlidir.

### Tekrar hesaplanabilir deneme

İlk ve son öğünlerin her biri 500 mg sodyum içerir. Toplam KH katkıları sırasıyla 0 ve 30 g'dır. İkinci öğündeki kurgusal besinin 100 gramında 10 g toplam KH ve 500 mg sodyum bulunur. İkinci öğün miktarı için 40, 75, 80, 90, 100, 101, 150 ve 200 g seçeneklerini ayrı ayrı dene.

1. İkinci öğün miktarı x g ise bu öğünde x / 10 g, gün boyunca 30 + x / 10 g toplam KH bulunur. İkinci öğünün payı yüzde olarak 100 × x / (300 + x) olur.
2. Günlük 35–45 g, ilk öğün en çok 0 g, ikinci öğün 8–10 g, son öğün en az 25 g koşullarını denetle. İkinci öğün için 80, 90 ve 100 g seçenekleri tüm KH sınırlarını sağlar.
3. Günlük sodyumu 1000 + 5 × x + dış katkı olarak hesapla. Dış katkı 0 veya 500 mg. Her iki durumda dört ayrı üst sınırı hem açık hem kapalı uçla dene.
4. Birleşimleri içerik sıralamasından önce say. Birden çok KH koşulunu ihlal eden aynı birleşim, ilgili sütuna bir defa girer.

| Dış katkı (mg) | Günlük sınır (mg) | Geçen | Yalnız sodyum ihlali | Yalnız KH ihlali | İki ihlal türü |
|---|---|---:|---:|---:|---:|
| 0 | < 1400 | 0 | 3 | 2 | 3 |
| 0 | < 1500 | 2 | 1 | 2 | 3 |
| 0 | < 1900 | 3 | 0 | 4 | 1 |
| 0 | < 2000 | 3 | 0 | 4 | 1 |
| 0 | ≤ 1400 | 1 | 2 | 2 | 3 |
| 0 | ≤ 1500 | 3 | 0 | 2 | 3 |
| 0 | ≤ 1900 | 3 | 0 | 4 | 1 |
| 0 | ≤ 2000 | 3 | 0 | 5 | 0 |
| 500 | < 1400 | 0 | 3 | 0 | 5 |
| 500 | < 1500 | 0 | 3 | 0 | 5 |
| 500 | < 1900 | 0 | 3 | 2 | 3 |
| 500 | < 2000 | 2 | 1 | 2 | 3 |
| 500 | ≤ 1400 | 0 | 3 | 0 | 5 |
| 500 | ≤ 1500 | 0 | 3 | 0 | 5 |
| 500 | ≤ 1900 | 1 | 2 | 2 | 3 |
| 500 | ≤ 2000 | 3 | 0 | 2 | 3 |

16 aramanın 10'unda ortak çözüm vardır. İkisinde iki koşul ayrı ayrı sağlanır. Dördünde en küçük porsiyon bile sodyum sınırını aşar. Yalnız ikinci grupta çelişki açıklaması beklenir. [Otomatik test](../tests/test_desktop_menu.py) 128 birleşimin sonuçlarını arama kodundan ayrı hesaplar. Bu taramada her arama için en fazla bir farklı içerik vardır.

### Editörde iki porsiyon

Geçici SR Legacy kataloğunda FDC 172688 için 32 veya 64 g, FDC 170287 için 100 g ve FDC 173424 için 50 g kullan. Sırayla öğünlerde en az 20 g, en çok 40 g, en çok 40 g ve günlük 20–80 g toplam KH koşullarını gir. Dış tuz 1,25 g, günlük sodyum sınırı 858,2 mg. Kontrol için önce açık, ardından kapalı sınır kullan.

| İlk öğün | Toplam KH denetimi | Sodyum denetimi |
|---|---|---|
| 32 g | 13,6672 g ile kahvaltı alt sınırının 6,3328 g altında | Açık sınırı karşılar |
| 64 g | 27,3344 + 18,58 + 0,56 = 46,4744 g. Öğün payları yaklaşık %58,82, %39,98 ve %1,20 | 358,2 + 500 = 858,2 mg. Açık uçta elenir, kapalı uçta geçer |

Karar tam değerlerle verilir. [Python açıklaması](../app/services/menu_review.py) miktar veya uzaklığı altı ondalık basamakla kayıpsız yazamıyorsa kesir gösterir. Sıfır uzaklıkta açık uç ihlali ayrıca belirtilir. Farklı birimler toplanmaz. Kaynaklar, gün ve öğünler değiştiğinde eski sonuç uygulanamaz.

**İnceleme durumu** · Teknik karşılaştırma Codex tarafından yürütüldü. A4 ve A5 için bağımsız klinik değerlendirme açık. Dış incelemede satır kimliği olarak dış katkıyı, işareti ve günlük sınırı birlikte kullan. Gözlenen ilk fark, karar, değerlendirici ve tarih ayrıca kaydedilmeli.
