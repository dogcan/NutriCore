# NutriCore yol haritası

Geliştirici Mehmet Doğcan Gündeş. Amaç bilimsel kaynakları izlenebilen, kişiselleştirilebilir profesyonel diyetisyen karar desteği ve beslenme analizi. Güncel sürüm [v0.9.0](CHANGELOG.md).

## v0.9.0 sonrası bütünleştirme

Öncelik danışan ve plan bütünlüğüdür. v1.0.0 başlamadı. Sürümler yayın kapsamını, aşağıdaki durumlar ise güncel teknik değerlendirmeyi gösterir.

- **Prototip** temel akışı örnek üzerinde gösterir.
- **İşlevsel** özellik tanımlı kapsamda çalışır ve otomatik testleri vardır.
- **Bütünleşik** özellik ilgili arayüz ve modüllerde ortak kurallarla çalışır.
- **Profesyonel kullanıma hazır** değerlendirmesi için veri bütünlüğü, erişim, kurtarma, hata yönetimi, kullanılabilirlik ve ilgili bilimsel doğrulamalar belgelenmelidir. Henüz bu düzeyde kabul edilen özellik yoktur.

| Sürüm | Kapsam | Durum | Kalan iş örneği |
|---|---|---|---|
| v0.3.2 | Öğün analiz motoru | Bütünleşik (v3) | Pişirme senaryolarının bağımsız denetimi |
| v0.3.3 | [Günlük beslenme planı](docs/daily.md) | Bütünleşik (v3) | Uzun geçmişte performans |
| v0.3.4 | [Hedeflerle besin alımını karşılaştırma](docs/targets.md) | İşlevsel | [Editör](docs/editor.md) ve [gelişim raporu](docs/progress-report.md) kayıtlı hedefleri karşılaştırır. |
| v0.3.5 | [Besin alternatifleri ve değişim sistemi](docs/exchanges.md) | İşlevsel | [Kayıtlı plan sürümlerinin satır farkları](docs/editor.md) editörde gösterilir. |
| v0.3.6 | [Kalıcı danışan kayıtları](docs/clients.md) | Bütünleşik (v3) | Erişim ve saklama politikaları |
| v0.3.7 | [Ortak hesaplama servisleri](docs/calculations.md) | Bütünleşik | Büyük dosyalarda performans |
| v0.4.0 | [İlk grafik kullanıcı arayüzü](docs/desktop.md) | İşlevsel | Uçtan uca oturum kurtarma |
| v0.5.0 | [Görsel diyet ve menü editörü](docs/editor.md) | Bütünleşik (v3) | Boş öğün taslakları |
| v0.6.0 | [Hastalıklara özgü klinik modüller](docs/profiles.md) | İşlevsel | Bağımsız bilimsel doğrulama |
| v0.7.0 | [Biyokimyasal değerlendirme](docs/laboratory.md) | Bütünleşik (v3) | Bağımsız doğrulama |
| v0.8.0 | [Gelişmiş sporcu beslenmesi](docs/sports.md) | İşlevsel | Tarihli takip |
| v0.9.0 | [Akıllı menü optimizasyonu](docs/optimization.md) | İşlevsel | Optimizasyon girdilerinin geçmişi |
| v1.0.0 | Kapsamlı kararlı sürüm · başlatılmadı | Planlandı | Kabul ölçütleri |

## v0.6.0 klinik modül sırası

1. Kronik böbrek hastalığı
2. [Diabetes mellitus · Tip 1, Tip 2, KH sayımı ve insülin ünitesi alıştırması](docs/diabetes.md)
3. Hipertansiyon
4. Kardiyovasküler hastalıklar
5. Karaciğer hastalıkları
6. Gastrointestinal hastalıklar
7. Obezite ve metabolik sendrom

## Çalışma sırası

1. Danışan kimliği ve oturum izolasyonu. [Mevcut sınırlar](docs/clients.md).
2. [İsteğe bağlı danışan şeması v2](docs/client-migration.md), vaka sürümleri ve yedekten dönüş kurgusal dosyalarda sınandı. Gerçek dosyalara otomatik geçiş yoktur.
3. [V3 çalışma alanı](docs/client-workspace.md) kalıcı öğünleri, tarihli planları, sürümleri, günlük taslakları ve ölçüm geçmişini kapsar.
4. Derlenmiş Windows uygulamasında kapanışı iptal etme, kaydetmeden çıkma ve değişiklik yokken çıkış kurgusal profille sınandı. [100 görüşme ve 1.000 arşiv kaydıyla](docs/client-workspace.md) raporlama ve aynı Windows profilinde yedekten dönüş sınandı. [Windows profili kaybında kurtarma seçenekleri](docs/client-migration.md#windows-profili-kaybolduğunda) belgelendi. Tam ve tek danışan yedeklerinde okuma hatası benzetildi. Gerçek profil geri yükleme denemesi açık kalıyor.
5. [Danışan takibi](docs/followup.md) v2 ve v3 için bütünleşik. Konsol ve masaüstü aynı görüşme geçmişini kullanır. Masaüstünde antropometri ve kompozisyon grafikleri işlevsel. Aynı gün birden fazla görüşme ve eski günlere aradan kayıt ekleme kapsam dışı.

Klinik kaynakların bağımsız doğrulaması, erişim ve saklama politikaları ayrıca izlenir.

## Kaldığımız yer · 28 Aralık 2026

Danışan takibi ve yedekten geri dönüş kurgusal Windows profillerinde sınandı. Uygulama v0.9.0 sürümünde. v1.0.0 geliştirmesi başlamadı.

[Danışan gelişim raporu](docs/progress-report.md) için ortak Python servisi ve masaüstü önizlemesi eklendi. PDF çıktısı sistemin yazdırma penceresinden alınır. Derlenmiş Windows uygulamasında yazdırma önizlemesi açıldı. 26 görüşme, 26 plan ve 26 laboratuvar sonucu içeren doğrudan A4 çıktısı (14 sayfa) ve Windows penceresinden kaydedilen PDF (15 sayfa) kontrol edildi. İki çıktıda da tüm kayıtlar bulundu.

[Uzun geçmişte A4 çıktısı](docs/progress-report.md) üç kez ölçüldü. 100 görüşmeli raporda önizleme ortancası 1,389 saniye, 40 sayfalık PDF üretimi ortancası 0,299 saniyeydi.

[Parolalı taşınabilir yedek](docs/portable-backup.md) için mimari öneri ve kabul senaryoları hazırlandı. Özellik henüz uygulanmadı. Windows 11 ve Python 3.13 üzerinde PyNaCl 1.6.2 bileşen denemesi tamamlandı. İlk anahtar türetme ortancası 324 ms, süreç tepe belleğinin ortancası 281 MiB oldu. [Kurgusal dosya prototipi](docs/portable-backup.md#kurgusal-dosya-prototipi) ayrı ortamda oluşturma ve doğrulama sağlar. Uygulamadaki gerçek veritabanlarına bağlı değildir.

[Kurgusal v3 aktarım denemesi](docs/portable-backup.md#kurgusal-v3-veritabanı-denemesi) aynı Windows hesabında ayrı dosyaya geri yüklemeyi kapsıyor. Ana uygulamadaki yedekleme değişmedi.

[Windows hesapları arasında aktarım provası](docs/portable-backup.md#windows-hesapları-arasında-aktarım-provası) 28 Aralık 2026’da kullanıcı tarafından doğrulandı. Aynı bilgisayardaki ikinci Windows hesabında kurgusal yedek geri yüklendi ve yeni Python sürecinde yeniden okundu.

[Prototip bütünlük incelemesinde](docs/portable-backup.md#uygulama-öncesi-bütünlük-incelemesi) iki okuma arasında değişen arşiv, ondalık gösterim, kaynak bağlantısı, danışan sınırı ve hedefte sonradan oluşan SQLite yardımcı dosyası için kontroller eklendi. Ana uygulamayla bütünleştirme başlamadı.

[Büyük yedeklerde kaynak kullanımı](docs/portable-backup.md#büyük-yedeklerde-kaynak-kullanımı) 400 vaka sürümü ve 4.000 plan kaydıyla ölçüldü. Prototipte korumalı SQLite içerikleri için boyut kontrolü eklendi. Dışa aktarma sırasında tepe bellek bu örnekte 336,59 MiB'den 311,06 MiB'ye indi.

[Düşük bellek ve aynı hedefe eşzamanlı yazma](docs/portable-backup.md#düşük-bellek-ve-eşzamanlı-dosya-oluşturma) kurgusal v3 prototipinde sınandı. Anahtar türetme hatası parola doğrulama hatasından ayrıldı. İki işlem aynı anda hedef oluşturmaya çalıştığında yalnız biri yayımlandı.

[V3 prototipinde disk doluluğu ve kesintiden dönüş](docs/portable-backup.md#disk-doluluğu-ve-kesintiden-dönüş) geçici dosyalarda sınandı. Windows'ta doğrulanmış dosya son adına taşınır. Yazma sırasında süreç aniden durursa geçici klasör kalabilir. Fiziksel güç kaybı sınanmadı.

[Windows kurulum provası](docs/portable-backup.md#kurulum-provası) Python paketlerinin izin devrini, eksik bağımlılığı ve aynı sürüm yeniden kurulduğunda kurgusal kaydın korunmasını denetler. Kullanıcı 28 Aralık 2026’da ikinci Windows hesabında kayıt oluşturma, yeniden açma ve profiller arası erişim kontrollerinin geçtiğini doğruladı.

[Windows deneme paketi](docs/windows-trial.md) ayrı bir derleme seçeneğidir. 0.8.0 koduyla oluşturulan kurgusal kayıt güncel kodla ve tekrar 0.8.0 ile okundu. Veritabanı değişmedi. Kurulum programıyla sürüm yükseltme ayrıca sınanmalıdır.
