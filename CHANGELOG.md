# NutriCore değişiklik geçmişi

Yerel Git etiketlerinden derlenen özet. İlk dönemler sürüm aralıklarıyla gösterilmiştir.

## Yayınlanmamış bütünleştirme çalışması

[Danışan takibi](docs/followup.md) için konsola Menü 46, masaüstüne tarihli görüşmeler, son görüşme düzeltmesi ve ölçüm grafikleri eklendi. Mevcut v2 ve v3 vaka sürümleri kullanılır.

Windows penceresi kaydedilmemiş düzenlemeler varken artık çıkış onayı ister. Kayıt işlemleri sürerken kapanış engellenir. Vaka, menü ve laboratuvar düzenlemeleri ayrı izlenir.

Danışan UUID’siyle oturum ayrımı, isteğe bağlı v2 vaka sürümleri ve v3 çalışma kayıtları eklendi. Konsolda 44 ve 45, masaüstünde plan arşivi ve laboratuvar geçmişi kullanılır. [Geçiş ve geri dönüş](docs/client-migration.md) ayrı dosyalar üzerinde yapılır. Uygulama sürümü v0.9.0 kalır.

## v0.9.0 · 15 Aralık 2026 · Akıllı menü optimizasyonu

Menü 43 ve masaüstü editöründe app/engine/optimization.py mevcut besin ve tariflerin kullanıcı tarafından izin verilen gramaj kombinasyonlarını karşılaştırır. Önizleme ayrı hesaplanır. Yalnız onaylanan değişiklik oturumdaki plana uygulanır. SQLite yazımı veya şema değişikliği yoktur.

## v0.8.0 · 15 Aralık 2026 · Gelişmiş sporcu beslenmesi

Menü 42 ve masaüstü editöründe dört antrenman yükü, ağırlığa göre günlük referanslar, kişisel hedef farkları, zamanlama, lösin ve BCAA tablosu eklendi. app/clinical/sports.py tam kapsamlı değerleri kullanır. Kullanılabilir KH eksikse toplam KH üzerinden hedef yorumu yapılmaz. Tek günlük oturum hesabı SQLite şemasını değiştirmez.

## v0.7.0 · 15 Aralık 2026 · Biyokimyasal değerlendirme

Menü 41 ve masaüstü Laboratuvar bölümünde raporun kendi sayısal sınırları ve isteğe bağlı iki tarih arasındaki fark değerlendirilir. Ortak Python modülü app/clinical/laboratory.py Decimal ile karşılaştırır. Aktif vakaya veya SQLite’a veri yazılmaz. Klinik eşik, tanı ve birim dönüşümü yoktur.

## v0.6.0 · 15 Aralık 2026 · Hastalıklara özgü klinik modüller

Menü 40 ve PlanReview.tsx, app/services/profile_view.py üzerinden app/clinical/plan_profiles.py kurallarını kullanır. [Klinik plan kılavuzu](docs/profiles.md) ilk örneklerin kapsamını açıklar. KBH ve diyabet akışları ayrı kalır.

## v0.6.0-dev.4 · 15 Aralık 2026 · İnsülin ünitesi alıştırması

- [Diyabet modülünde](docs/diabetes.md) yöntem, insülin türü ve günlük toplam alanları eklendi. Yaklaşık İ/K tahmini ve elle girilen oranla hesaplanan teorik öğün KH bileşeni ayrı sunulur. Tedavi dozu ve pompa ayarı önerilmez.

## v0.6.0-dev.3 · 15 Aralık 2026 · Karbonhidrat sayımı

- [Menü 39 ve masaüstü](docs/diabetes.md) besin, öğün ve gün için KH değişimlerini gösterir. İleri alıştırmada tahmin, İ/K, İDF ve öğün öncesi ve sonrası glukoz değerleri elle girilir. Doz hesabı yoktur.

## v0.6.0-dev.2 · 15 Aralık 2026 · Diyabet

- [Tip 1 ve Tip 2 diyabet](docs/diabetes.md) için masaüstü editörü ve Menü 39’da öğün dağılımı, elle girilen hedefler ve lif karşılaştırması eklendi. Vaka kaydı ve şema değişmedi.

## v0.6.0-dev.1 · 15 Aralık 2026 · Klinik modüller

- [KBH eğitim karşılaştırması](docs/kidney.md) masaüstü editöründe ve Menü 38’de kullanılabilir. Evre, hesap ağırlığı ve klinik kapsam ayrıca doğrulanır. Bu önizleme v0.6.0 kapsamının ilk bölümüdür.

## v0.5.0 · 15 Aralık 2026 · Görsel diyet ve menü editörü

[Menü editörü](docs/editor.md) öğün düzenleme, sürükle bırak, yerel besin ve tarif arama, canlı günlük toplamlar ve eksik veri görünümü sunar.

## v0.4.0 · 15 Aralık 2026 · İlk masaüstü arayüzü

[Windows masaüstü](docs/desktop.md) kurgusal vaka açma, yeni kopya kaydetme, canlı BKİ ve referans ağırlık görünümü sunar. Konsol menüleri korunur.

## v0.3.7 · 15 Aralık 2026 · Ortak hesaplama servisleri

[Ortak servisler](docs/calculations.md) vaka BKİ özeti, öğün, günlük plan, hedef karşılaştırması ve değişim önizlemesini konsoldan ayırır. Birim uyuşmazlığında değişim durur.

## v0.3.6 · 15 Aralık 2026 · Kalıcı danışan kayıtları

[Menü 37](docs/clients.md) kurgusal vakaları ayrı kaydeder, açar, yedekler ve siler.

## v0.3.5 · 15 Aralık 2026 · Besin değişimi

- [Menü 36](docs/exchanges.md) günlük plandaki bir satır için tek ögeye veya klasik değişim grubuna göre alternatif hesaplar. Önizlemede günlük değerler karşılaştırılır. Yalnızca onaylanan seçim oturum planını değiştirir.

## v0.3.4 · 15 Aralık 2026 · Hedef karşılaştırması

- [Menü 35](docs/targets.md) günlük planı onaylanmış vaka hedefleriyle veya manuel değer ve aralıklarla karşılaştırır.
- Eksik öğünleri gösterir. Eksik toplamdan kesin fark veya hedef yüzdesi üretmez.

## v0.3.3 · 15 Aralık 2026 · Günlük beslenme planı

- [Menü 34](docs/daily.md) ile tek günlük plan, öğün düzenleme, kopyalama, sıralama ve besin taşıma eklendi.
- Gün toplamı, tam verili öğün sayısı ve eksik öğünler raporlanır. Enerji payları yalnız tam ve pozitif gün toplamında hesaplanır.
- Menü 33 taslağı ayrı tutulur. Şema değişikliği yoktur.

## v0.3.2 · 15 Aralık 2026 · Öğün analizi

- [Menü 33](docs/meal.md) ile besinler, kayıtlı tarifler ve bütünleşik pişirme sonuçları tek öğünde birleştirilebilir.
- Gram, ev ölçüsü ve kesirli porsiyon girişleri, satır düzenleme, öğün toplamı, 100 g karşılığı ve eksik veri kapsamı eklendi.
- Menü 33 kataloğu salt okunur açar. Taslak oturum belleğinde tutulur. Şema geçişi gerekmez.

## v0.3.1.1 · 15 Aralık 2026 · Bakım

- Devralma incelemesi için çalışma kuralları, yol haritası, sürüm geçmişi, mimari ve bilimsel standartlar belgelendi.
- Hasta modeli doğrudan değişikliğe ve sonlu olmayan ölçümlere kapatıldı. Merkezi rapor hesabında açık uygunluk bilgisi zorunlu oldu.
- BKİ sınırındaki sayısal hata giderildi. GLIM ağırlık kaybı karşılaştırması ortaklaştırıldı.
- Reçete okumaları gruplandı. Tam toplam ve bilinen katkı için ortak hesap eklendi.
- Su ve mineral referans bağlantıları merkezileştirildi. README ve Git dışlama kuralları güncellendi.
- Kaynak bağlantıları merkezi dizine taşındı. Klinik hesaplamalar konsoldan ayrıldı. Enerji katsayılarında ve besin miktarlarında ondalık hesap standartlaştırıldı.
- V1 veritabanını koruyan, ayrı yedek ve v2 kopyası oluşturan isteğe bağlı geçiş eklendi.
- [Bilimsel denetim](SCIENTIFIC_STANDARDS.md) ve geçiş testleri genişletildi.

## v0.3.1 · 44d13ca

- Tek porsiyonda su ve yağ dengesi, kalan girdilerden enerji ve makro tahmini. [Varsayımlar](docs/balance.md)

## v0.3.0 · 00f5cb3

- Bütünleşik reçete analizi, girdi ve son ürün için ayrı veri kapsamı.

## v0.2.9 · 7673bd1

- Kart malzemelerini USDA kayıtlarına bağlayan profiller ve besin analizi.

## v0.2.8 · 292c0df

- Standart kartlar, ev ve toplu beslenme üretim miktarları, kart revizyonları.

## v0.2.7 · 6842e34

- Pişirme verimi ve seçili USDA korunma katsayıları. [Yöntem](docs/cooking.md)

## v0.2.6 · da3e6fd

- SQLite üzerinde tarifler, net malzeme ve porsiyon hesapları.

## v0.2.0 – v0.2.5

- SQLite katalog, USDA SR Legacy, Türkçe arama, filtre ve karşılaştırma, genişletilmiş besin ögeleri, sporcu özeti ve ev ölçüleri.

## v0.1.0 – v0.1.9.1

- Enerji denklemleri ve seçimleri, aktivite, hedef ve stres kontrolleri, makro ve protein hesapları, su, mineraller ve merkezi vaka raporu.

## v0.0.2 – v0.0.9

- Hasta doğrulama, BKİ, referans ve düzeltilmiş ağırlık, kaynaklar, klinik kurallar, antropometri, ağırlık geçmişi, kompozisyon ve çoklu vaka oturumu.
