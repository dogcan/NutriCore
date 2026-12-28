# Danışana bağlı plan ve ölçümler

Yalnız kurgusal eğitim vakaları kullan. Uygulama sürümü v0.9.0 olarak kalır. Bu işlemler [isteğe bağlı v3 danışan dosyasını](client-migration.md) gerektirir. V1 ve v2 dosyaları açılabilir. Uygulama kendiliğinden şema yükseltmez.

## Konsol

1. Menü 37 → 2 ile kayıtlı danışanı aç. Yeni vaka için v3 dosyasında 37 → 7 ile ilk kaydı oluştur. Vaka düzenlendiğinde 37 → 8 ile güncelle. Ayrı kopya kaydetmek mevcut oturumun sahibini değiştirmez.
2. Menü 33 ile öğün hazırla. **44 → 5** tek öğünü saklar. **44 → 2** ile bu kaydı seçince Menü 33 taslağına alabilirsin. **34 → 2** ile öğünün bir kopyasını günlük plana ekle.
3. **44 → 1** tarih ve başlıkla günlük plan oluşturur. Aynı tarihte birden çok plan olabilir. Açık planı başka bir tarihe kopyalamak için yine 1 kullan. Her kopya ayrı bir seri başlatır. Menü 21 tercihleri varsa onayla hesaplanan hedefleri de plana ekleyebilirsin.
4. **44 → 2** seçilen planı açar. **44 → 8** açık taslağı değiştirmeden kaydı ve varsa saklanan hedefleri gösterir. Menü 35 güncel vaka tercihlerini kullanmaya devam eder.
5. Düzenleme, değişim veya optimizasyon sonrasında **44 → 3** aynı plana yeni sürüm ekler. **44 → 4** eski bir sürümü yeni kayıt olarak geri getirir. Geçmiş sürümler korunur.
6. **44 → 9** kayıtlı planın besinlerini ve standart tariflerini güncel katalogla yeniden hesaplar. Sonucu incele ve taslağa aktarmayı onayla. Kayıt için ayrıca 1 veya 3 seç. Ayrıntılı pişirme senaryolarını Menü 33 ile yeniden doğrula.
7. **45** danışanın ölçüm geçmişini gösterir. Yeni ölçümde önceki kaydı seçebilir ve karşılaştırılabilirliği onaylayabilirsin. Test, laboratuvar/yöntem, birim ve örnek koşulları eşleşmeli. Önceki tarih daha eski olmalı. [Ölçüm kapsamı](laboratory.md) geçerlidir. Menü 41 bağımsız eğitim örneğidir.

## Masaüstü

Kayıtlar bölümünden v3 danışanını aç. Menü editöründeki plan arşivi yalnız o danışanın planlarını, tek öğünlerini ve taslaklarını gösterir. Seçilen tek öğün bir öğünlük plan olarak açılır. **Ayrı plan kaydet** yeni seri oluşturur. **Yeni sürüm kaydet** açık planın tarihi aynı kaldığında kullanılabilir. **Eski sürümü geri yükle** önceki sürümün içeriğini yeni sürüm olarak ekler. **Güncel katalogla aç** yeniden hesaplama içindir. Eski içeriği doğrudan görmek için **Seçileni aç** kullan.

Yalnız dolu öğünler kaydedilir. Plan açıldığında bağlı klinik formlar ve önizlemeler sıfırlanır. Önceden saklanmış satırlarda Python kaynak değerleri danışanın şifreli kaydından okur. Miktar değişmedikçe özgün porsiyon ve hassasiyet korunur. Gram düzenlemek o satırı net grama çevirir.

Laboratuvar bölümünde **Ölçümü bu danışana kaydet** seçimini yap ve kaydı onayla. Geçmişten karşılaştırmak için önceki ölçüm bölümünü genişlet. Oturum tablosunu temizlemek kayıt geçmişini silmez.

## Taslak kurtarma

- Otomatik kayıt varsayılan olarak kapalıdır. **44 → 6** veya **Taslağı sakla** dolu günlük planı şifreli kurtarma kaydına yazar. Yeni oturumda danışanı açıp arşivden taslağı seç.
- **44 → 7** etkinse 34, 36 veya 43 menüsünden normal dönüşte değişmiş dolu günlük plan saklanır. Masaüstünde **Otomatik taslak** etkinse düzenlemeden yaklaşık 1,4 saniye sonra kayıt denenir. Kaydın tamamlandığını kontrol et. Son başarılı kayıttan sonraki değişiklikler kaybolabilir.
- Taslak resmî plan geçmişine sürüm eklemez. İlgili taslak plan olarak kaydedildiğinde aynı SQL işleminde temizlenir. Hata halinde önceki kayıt korunur. Tek öğün, kaydedilmemiş vaka, laboratuvar formu, boş öğünler ve klinik form girdileri otomatik taslağa dahil değildir.
- Başka bir oturum daha yeni plan sürümü kaydettiyse eski sürümden güncelleme reddedilir. Düzenlemeleri yeni plan olarak saklayabilirsin. Vaka sürümü değişmişse yeniden açmadan önce açık çalışmayı kontrol et. Birleştirme otomatik değildir.

## Saklama sınırları

Plan günü ile UTC kayıt zamanı ayrı tutulur. Geçmiş hesaplar kaydedilmiş değerler üzerinden mevcut Python motoruyla üretilir. Eski hesap motorunun çalıştırılabilir kopyası tutulmaz. Eksik katkı ve sıfır ayrımı korunur. Klinik sonuç, tanı veya tedavi önerisi üretilmez.

V3 tek danışan yedeği bütün vaka sürümlerini ve ilişkili çalışma kayıtlarını içerir. **37 → 9** bu geçmişi yeni kimliklere aktarır. **37 → 4** yalnız son vakayı oturuma alır. **37 → 5** ilgili danışanı tüm sürüm, plan, taslak ve ölçümleriyle birlikte siler. Yedekler ayrıca yönetilir.

## Uzun geçmiş denemesi · 28 Aralık 2026

`tests/test_workspace.py::test_long_history_round_trip` geçici v3 dosyasında aynı etiketli iki kurgusal danışan kullanır. Birinde 100 ardışık görüşme, her görüşmede tek öğünlü bir planın dokuz sürümü ve bir laboratuvar sonucu bulunur. Diğer danışanın arşivi boştur. Görüşmeler geçmiş ağırlıkları da taşır.

Windows üzerinde üç ayrı test çalışmasında yaklaşık 2,5 MiB SQLite dosyalarıyla ölçülen Python servis süreleri aşağıdadır. Test verisi üretimi ölçüm dışındadır.

| İşlem | Ortanca (s) | En kısa–en uzun (s) |
|---|---:|---:|
| Gelişim raporu | 0,586 | 0,565–0,610 |
| Doğrulamalı yedekleme | 1,160 | 1,117–1,165 |
| Yeni dosyaya geri yükleme | 1,159 | 1,135–1,216 |
| Geri yüklenen 1.000 arşiv kaydını okuma | 0,553 | 0,549–0,579 |
| Geri yüklenen rapor | 0,547 | 0,534–0,554 |

Rapor her tarihte dokuzuncu plan sürümünü ve ilgili laboratuvar sonucunu gösterdi. Geri yüklemeden sonra 100 vaka sürümü ve 1.000 arşiv kaydı oluşturulan nesnelerle, rapor ise ilk raporla karşılaştırıldı. Üç denemede de eşleştiler.

Süreleri yeniden görmek için AGENTS.md içindeki korumalı test komutunun pytest argümanlarına `-s` ve `tests/test_workspace.py::test_long_history_round_trip` ekle. Süreler yerel ölçümdür. Test başarı ölçütü veri bütünlüğüdür. Büyük öğünler, arayüz çizimi, PDF üretimi ve farklı Windows profiline kurtarma bu denemeye dahil değildir.
