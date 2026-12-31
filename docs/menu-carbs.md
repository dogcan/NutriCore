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
