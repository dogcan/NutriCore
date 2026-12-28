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
| v0.3.4 | [Hedeflerle besin alımını karşılaştırma](docs/targets.md) | İşlevsel | Masaüstünde kayıtlı hedef karşılaştırması |
| v0.3.5 | [Besin alternatifleri ve değişim sistemi](docs/exchanges.md) | İşlevsel | Satır bazında değişiklik raporu |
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
4. Derlenmiş Windows uygulamasında kapanışı iptal etme, kaydetmeden çıkma ve değişiklik yokken çıkış kurgusal profille sınandı. Yüksek kayıt sayısı ve Windows profili kaybından kurtarma ayrıca değerlendirilecek.
5. [Danışan takibi](docs/followup.md) v2 ve v3 için bütünleşik. Konsol ve masaüstü aynı görüşme geçmişini kullanır. Masaüstünde antropometri ve kompozisyon grafikleri işlevsel. Aynı gün birden fazla görüşme ve eski günlere aradan kayıt ekleme kapsam dışı.

Klinik kaynakların bağımsız doğrulaması, erişim ve saklama politikaları ayrıca izlenir.

## Kaldığımız yer · 28 Aralık 2026

Danışan takibi ve yedekten geri dönüş kurgusal Windows profillerinde sınandı. Uygulama v0.9.0 sürümünde. v1.0.0 geliştirmesi başlamadı.

**Sıradaki çalışma danışan gelişim raporu ve PDF çıktısı.** İlk adım, seçilen danışanın görüşmelerini, ölçüm grafiklerini, beslenme planlarını ve laboratuvar kayıtlarını tek raporda birleştirecek veri akışını incelemek. [Görüşme geçmişi](docs/followup.md) ve [v3 çalışma alanı](docs/client-workspace.md) başlangıç noktalarıdır. Raporlama henüz uygulanmadı.
