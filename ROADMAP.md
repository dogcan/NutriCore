# NutriCore yol haritası

Geliştirici Mehmet Doğcan Gündeş. Amaç bilimsel kaynakları izlenebilen, kişiselleştirilebilir profesyonel diyetisyen karar desteği ve beslenme analizi. Güncel sürüm [v0.9.0](CHANGELOG.md).

| Sürüm | Kapsam |
|---|---|
| v0.3.2 | Öğün analiz motoru · tamamlandı |
| v0.3.3 | [Günlük beslenme planı](docs/daily.md) · tamamlandı |
| v0.3.4 | [Hedeflerle besin alımını karşılaştırma](docs/targets.md) · tamamlandı |
| v0.3.5 | [Besin alternatifleri ve değişim sistemi](docs/exchanges.md) · tamamlandı |
| v0.3.6 | [Kalıcı danışan kayıtları](docs/clients.md) · tamamlandı |
| v0.3.7 | [Ortak hesaplama servisleri](docs/calculations.md) · tamamlandı |
| v0.4.0 | [İlk grafik kullanıcı arayüzü](docs/desktop.md) · tamamlandı |
| v0.5.0 | [Görsel diyet ve menü editörü](docs/editor.md) · tamamlandı |
| v0.6.0 | [Hastalıklara özgü klinik modüller](docs/profiles.md) · tamamlandı |
| v0.7.0 | [Biyokimyasal değerlendirme](docs/laboratory.md) · tamamlandı |
| v0.8.0 | [Gelişmiş sporcu beslenmesi](docs/sports.md) · tamamlandı |
| v0.9.0 | [Akıllı menü optimizasyonu](docs/optimization.md) · tamamlandı |
| v1.0.0 | Kapsamlı kararlı sürüm |

## v0.6.0 klinik modül sırası

1. Kronik böbrek hastalığı
2. [Diabetes mellitus · Tip 1, Tip 2, KH sayımı ve insülin ünitesi alıştırması](docs/diabetes.md)
3. Hipertansiyon
4. Kardiyovasküler hastalıklar
5. Karaciğer hastalıkları
6. Gastrointestinal hastalıklar
7. Obezite ve metabolik sendrom

## Önerilen öncelikler

1. [Öğün analizi](docs/meal.md) hazır. Günlük hedeflerle karşılaştırma yapılırken öğünlerin kısmi verilerini ve kaynaklarını koru.
2. Hasta modeli ve merkezi hesap uygunluğu güçlendirildi. Kalan klinik kaynakların bağımsız doğrulamasını sürdür.
3. Katalog geçişi hazır. Kalıcı danışan kayıtlarından önce danışan şemasını, yedekten dönüşü, erişim yetkilerini ve veri saklama politikasını test et.
4. Konsoldan ayrılan servisleri ileride ortak arayüzlerde kullan. SQLite bağımlı reçete işlemlerini ayrıca değerlendir.

Türkçe masaüstü arayüzünde açık ve koyu tema, sürükle bırak, canlı hesaplar, grafikler ve PDF raporları hedefleniyor. Masaüstü teknolojileri Tauri, React, TypeScript ve Tailwind CSS olarak seçildi.
