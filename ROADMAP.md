# NutriCore yol haritası

Geliştirici Mehmet Doğcan Gündeş. Amaç bilimsel kaynakları izlenebilen, kişiselleştirilebilir profesyonel diyetisyen karar desteği ve beslenme analizi. Güncel sürüm [v0.9.0](CHANGELOG.md).

## v0.9.0 sonrası bütünleştirme

Windows CI tüm testleri ve [paketli hesap aktarımını](docs/windows-trial.md) çalıştırır. Linux CI, Windows profiline bağlı testler dışında çekirdeği ve profil koruması olmadığında kaydın reddedilmesini sınar.

Öncelik danışan ve plan bütünlüğüdür. v1.0.0 başlamadı. Sürümler yayın kapsamını, aşağıdaki durumlar ise güncel teknik değerlendirmeyi gösterir.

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
