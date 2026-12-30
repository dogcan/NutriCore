# NutriCore yol haritası

Geliştirici Mehmet Doğcan Gündeş. Amaç bilimsel kaynakları izlenebilen, kişiselleştirilebilir profesyonel diyetisyen karar desteği ve beslenme analizi. Güncel sürüm [v0.9.0](CHANGELOG.md).

## Birinci hedef · Hastalık profillerine göre otomatik menü oluşturma

30 Aralık 2026 · NutriCore'un en büyük geliştirme çalışması ve en çok zaman ayıracağımız alan [otomatik menü oluşturma](docs/automatic-menu.md). Bilimsel inceleme, katalog, optimizasyon, editör ve doğrulama çalışmalarını bu hedef etrafında planla. Her çalışma döneminde önce ana plandaki ilk açık aşamayı değerlendir. Ayrılan ve gerçekleşen emeği, kapanan kabul senaryolarını ve engelleri kaydet. Diğer özelliklerin sırasını bu hedefe katkısına göre belirle.

İlk teslim, kurgusal örnekler üzerinden kural kaynaklarını, zorunlu girdileri ve üretimi durduran durumları tanımlamak. Ardından tek günlük menü üretimi, tek profil, çoklu profil ve haftalık planlama gelecek. Her aşamanın ilerleme koşulları ana planda. Sürüm ve klinik kullanım taahhüdü yoktur.

## 1.0 öncesi destekleyici çalışmalar

Hedef, diyetisyenlerin kullanabileceği ve ileride ticari dağıtıma hazırlanabilecek bir masaüstü platformu. Mevcut tasarım korunarak modernleştirilecek. Eğitim kapsamı ve kurgusal vaka sınırı geçerlidir.

1. **Kayıt bütünlüğü.** Açılamayan kayıt sayısını bildir, kopya ve güncelleme durumunu ayır, açık danışanın kısa kimliğini göster. Kayıt denetimi ve kurtarma akışını sınayarak tamamla.
2. **Dosya ve oturum.** Yeni profilde ilk kayıt v3 oluşturur. Masaüstü ayrı v3 kopyası ve özgün sürüm yedeği hazırlayabilir. [Çevrimdışı etkinleştirme ve geri dönüş](docs/client-migration.md) bakım komutuyla yapılır. Kayıtlı v3 vakalarında [vaka, görüşme ve laboratuvar taslaklarının kurtarılması](docs/desktop.md) isteğe bağlıdır. [Menü taslakları](docs/client-workspace.md) boş öğünleri de saklar. Kurulu pakette ilk kaydı, yeniden açmayı, etkinleştirmeyi ve geri dönüşü doğrula.
3. **Performans.** [Listeleme, uzun geçmiş ve 200 satırlık plan ölçümleri](docs/client-workspace.md) kaydedildi. Farklı katalog girdilerinin maliyetini ve kurulu arayüzde uçtan uca süreyi ayrıca ölç.
4. **Danışan dosyası.** Genel bakış son altı görüşmenin ağırlık grafiğini, son planı ve son laboratuvar tarihini gösterir. Ölçümlere, görüşmelere, menü editörüne, laboratuvara ve gelişim raporuna aynı ekrandan erişilir. Taslaklar özete dahil edilmez.
5. **Editör.** Geri alma, yineleme, öğün kopyalama, arşivden şablon kullanımı ve hedef karşılaştırması mevcut. [Günlük alternatifler](docs/desktop.md#günlük-menü-oluşturma) kurgusal hedeflerle önizlenebilir, açık onayla uygulanabilir ve tek adımda geri alınabilir. [Katalogdan](docs/desktop.md#katalogdan-öğün-kurma) besin, tarif ve kayıtlı ölçüler seçilebilir. Tek satır değiştirilebilir. Dışlama ve tercihler seçilen FDC numaralarıyla sınırlı. Kurulu pakette doğrulama ve profil incelemesi açık.
6. **Bilimsel izlenebilirlik.** Modülleri kaynak ve bağımsız örneklerle incele. Formül, girdi, yuvarlama, varsayım, geçerlilik sınırı ve eksik veri kapsamını arayüzde açıkla. Kapsam ölçüsünü kullanmadan önce tanımla.
7. **Çıktılar.** Uzun tabloları, Türkçe karakterleri ve sayfa geçişlerini gerçek A4 PDF çıktısında denetle.
8. **Dağıtım.** Kurulu uygulamada yükseltme, kesinti, yedek ve ikinci profilde kurtarmayı sına. Lisans, imza ve bağımsız inceleme kararlarını kaydet.
9. **Kabul.** Aşağıdaki uçtan uca senaryoları kurulu paketle tekrarla ve sonuçları belgele.

## v0.9.0 sonrası bütünleştirme

Windows CI tüm testleri ve [paketli hesap aktarımını](docs/windows-trial.md) çalıştırır. Linux CI, Windows profiline bağlı testler dışında çekirdeği ve profil koruması olmadığında kaydın reddedilmesini sınar.

Danışan ve plan bütünlüğü bütün aşamalarda kabul koşuludur. v1.0.0 başlamadı. Sürümler yayın kapsamını, aşağıdaki durumlar ise güncel teknik değerlendirmeyi gösterir.

- **Prototip** temel akışı örnek üzerinde gösterir.
- **İşlevsel** özellik tanımlı kapsamda çalışır ve otomatik testleri vardır.
- **Bütünleşik** özellik ilgili arayüz ve modüllerde ortak kurallarla çalışır.
- **Profesyonel kullanıma hazır** değerlendirmesi için veri bütünlüğü, erişim, kurtarma, hata yönetimi, kullanılabilirlik ve ilgili bilimsel doğrulamalar belgelenmelidir. Henüz bu düzeyde kabul edilen özellik yoktur.

[Modül durumları ve klinik çalışma sırası](docs/module-status.md) · [Bilimsel standartlar](SCIENTIFIC_STANDARDS.md) · [Windows denemesi](docs/windows-trial.md)

## Sağlamlaştırma sırası

| Öncelik | Durum | Tamamlanma ölçütü |
|---|---|---|
| Hata yönetimi | Gelişim raporunda beklenen mesaj gösterilir | İç hata ve kayıt ayrıntıları gizli kalır |
| Windows testleri | [İlk başarılı tam çalışma](https://github.com/dogcan/NutriCore/actions/runs/52407233355) | Her yeni değişiklikte iki iş de geçer |
| Kurulum | [Windows provasında](https://github.com/dogcan/NutriCore/actions/runs/52389359565/job/162049701358) yükseltme ve kaldırma sonrası kayıt korundu | Kurulu arayüzde ilk kaydı kapatıp yeniden açma doğrulanır |
| [Taşınabilir yedek](docs/portable-backup.md) | Konsol ve masaüstünde v1–v3 için deneysel, günlük profil kopyası isteğe bağlı | Yeni masaüstü paketinde ikinci hesapla dönüş ve bağımsız güvenlik incelemesi tamamlanır |
| Dağıtım | [Lisans ve dağıtım kararları](docs/distribution.md) açık | Lisans, üçüncü taraf bildirimleri ve imzalama kararı kaydedilir |

## v1.0 için önerilen kabul ölçütleri

- Aynı etiketli iki kurgusal danışanı tarih ve kısa kimlikle ayır. Vaka geçişini iptal edince açık danışan ve kaydedilmemiş taslaklar korunmalı.
- Seçilen danışanın menüsünü kaydet, yeni sürüm oluştur ve önceki sürümle karşılaştır. Danışan değişince başka bir kişiye ait plan veya ölçüm görünmemeli.
- Kurulu uygulamayı kapatıp açtıktan sonra son kaydı ve planı doğrula. İkinci profilde parolalı yedekten ayrı dosyaya dönüşü kurulu arayüz üzerinden tekrarla.

## Belgeler

- [Danışan kimliği ve oturum](docs/clients.md), [v2 geçmişi ve profil kaybı](docs/client-migration.md), [v3 çalışma alanı](docs/client-workspace.md)
- [Tarihli takip](docs/followup.md), [plan değişiklikleri](docs/editor.md), [rapor ve çıktı ölçümleri](docs/progress-report.md)
- [Yedek ölçümleri ve kurtarma sınamaları](docs/portable-backup.md), [kurulum testleri](docs/windows-trial.md)
