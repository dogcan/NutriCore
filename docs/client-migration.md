# Danışan dosyasının çevrimdışı bakımı

Bu işlemler yalnız kurgusal vakalar içindir. V2 isteğe bağlıdır. Uygulama sürümü v0.9.0 kalır. V1 kopya kaydetmeyi destekler. V2 aynı danışan kimliği altında vaka sürümlerini saklar. V3 ayrıca [plan, öğün, taslak ve laboratuvar geçmişini](client-workspace.md) saklar ve yedekler.

## Ön hazırlık

- Konsolu, masaüstünü ve dosyaya erişen diğer süreçleri kapat. Yazma sırasında geçiş yapma.
- Aynı Windows profilini kullan. Depo dışında erişimi sınırlandırılmış, ayrı yedek ve çalışma dizinleri oluştur. İki kopyaya ve işlem günlüğüne yetecek alan ayır. Yedek için ayrı bir disk tercih et.
- Kaynak mevcut olmalı. Hedef dosyalar yeni olmalı. Yanında SQLite yardımcı dosyası bulunan yollar reddedilir. Yardımcı dosyaları silme. Önce temiz kapanış ve dosya bütünlüğünü kontrol et.
- Aşağıdaki yollar yalnız örnek kurgusal dosyaları gösterir. Proje kökünde PowerShell kullan. Her komuttan sonra `$LASTEXITCODE` değerini denetle. Sıfır dışında bir değerde dur. Başarısız işlemin kısmi çıktısını kullanma. Yeniden denerken yeni yollar seç.

## Geçiş

```powershell
$python = '.\.venv\Scripts\python.exe'
$source = 'D:\Egitim\Kaynak\clients.sqlite3'
$backup = 'E:\Korumali\onceki-v1.sqlite3'
$output = 'D:\Egitim\Yeni\clients.sqlite3'
& $python -B -m app.services.client_maintenance verify $source
if ($LASTEXITCODE -ne 0) { throw 'Kaynak doğrulanamadı' }
& $python -B -m app.services.client_maintenance migrate $source $backup $output
if ($LASTEXITCODE -ne 0) { throw 'Geçiş başarısız' }
& $python -B -m app.services.client_maintenance verify $backup
if ($LASTEXITCODE -ne 0) { throw 'Yedek doğrulanamadı' }
& $python -B -m app.services.client_maintenance verify $output
if ($LASTEXITCODE -ne 0) { throw 'Çıktı doğrulanamadı' }
```

Kaynak ve yedek v1, çıktı v2 olmalı. Üç dosyada danışan sayısı ve ilk vaka sayısı eşleşmeli. Geçiş, içeriği ve kimlikleri karşılaştırır. Aynı etiketli iki vaka iki danışan olarak kalır. Eski v1 içeriğinin kimliği şifreli bölümde yer almadığından geçmişteki yanlış eşlemeler kendiliğinden tespit edilemez.

Araç etkin dosyayı değiştirmez. Uygulama her zaman kullanıcı profilindeki NutriCore/clients.sqlite3 yolunu kullanır. Etkinleştirme ayrıca planlanmalıdır. Özgün dosya, yedek ve eski uygulama korunmalıdır. Eski uygulama v2 dosyasını açamaz.

## V2 üzerinden v3 oluşturma

V1 kullanıyorsan önce yukarıdaki v2 geçişini tamamla. Önceden doğrulanmış v2 dosyan varsa onu kaynak olarak seç. Aşağıdaki örnekte $output v2 dosyasıdır. Yedek ve yeni hedef farklı, boş yollar olmalıdır.

```powershell
$v2backup = 'E:\Korumali\gecis-v2.sqlite3'
$v3 = 'D:\Egitim\Calisma\clients.sqlite3'
& $python -B -m app.services.client_maintenance workspace $output $v2backup $v3
if ($LASTEXITCODE -ne 0) { throw 'V3 geçişi başarısız' }
& $python -B -m app.services.client_maintenance verify $v3
if ($LASTEXITCODE -ne 0) { throw 'V3 doğrulanamadı' }
```

V3 eski danışan ve vaka sürümü kimliklerini korur. Geçişte çalışma tablosu boş başlar. Doğrulama sayıları yalnız danışan ve vaka sürümlerini gösterir. V3 çalışma kayıtları da okunup doğrulanır. İlk geçiş ve sonraki tam yedekler etkin dosyayı değiştirmez.

## Tam yedek ve geri dönüş

```powershell
$full = 'E:\Korumali\tam-v2.sqlite3'
& $python -B -m app.services.client_maintenance backup $output $full
if ($LASTEXITCODE -ne 0) { throw 'Tam yedek başarısız' }
& $python -B -m app.services.client_maintenance restore $full 'D:\Egitim\Deneme\clients.sqlite3'
if ($LASTEXITCODE -ne 0) { throw 'Geri yükleme başarısız' }
```

V3 için önceki örnekteki $output yerine $v3 ve yeni hedef adları kullan. Tam geri yükleme aynı şemayı, danışan kimliklerini ve tüm vaka sürümlerini korur. V1’e geri dönmek için `restore` ile geçiş öncesindeki v1 yedeğini farklı, boş bir hedefe çıkar. Yeni v2 kayıtları v1 yedeğinde bulunmaz. Geri dönüşten önce güncel v2 dosyasının tam yedeğini alıp doğrula. Sürüm düşürme ve otomatik birleştirme yoktur.

Menü 37’deki tek danışan yedeği ayrı bir biçimdir. [Danışan kılavuzundaki](clients.md) adımları kullan. Tam yedek de tek danışan yedeği de Windows profiline bağlıdır. Dosya kopyası tek başına profil kaybına karşı kurtarma sağlamaz.

## Kapsam

Doğrulama tüm vaka sürümlerini bellekte açar. Büyük dosyalarda süre ve bellek gereksinimi artar. Başarılı kontrol, o profildeki okunabilirliği ve veri tutarlılığını kapsar. Erişim yetkilerini, geçmişin dışarıdan eksiltilmediğini veya klinik geçerliliği kanıtlamaz.

## Korumalı yedek açılamadığında

V3 tam yedeğinde vaka veya plan okunurken Windows veri koruma katmanının hata vermesi ayrı ayrı benzetildi. `test_unreadable_backup_stops_before_restore` doğrulamanın ve geri yüklemenin hata verdiğini, hedefin oluşturulmadığını ve kaynak ile yedeğin değişmediğini denetler. Benzetim kaldırıldığında aynı profil üzerinden yedek tekrar açıldı ve kayıtlı plan karşılaştırıldı.

Bu test gerçek Windows profili kaybından kurtarmayı doğrulamaz. Okunamayan yedeği ve özgün dosyayı koru. Erişim yeniden sağlandığında yukarıdaki doğrulama ve geri yükleme adımlarını ayrı bir hedefle uygula.

## Windows profili kaybolduğunda

NutriCore v0.9.0 hem tam veritabanında hem tek danışan yedeğinde Windows kullanıcı kapsamındaki DPAPI korumasını kullanır. [Microsoft'un CryptProtectData açıklamasına](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) göre içeriği açmak genellikle aynı kullanıcı kimlik bilgilerini ve aynı bilgisayarı gerektirir. Yönetilen dolaşım profilleri bir istisna olabilir. Geçici veri dizini değiştirmek farklı bir Windows hesabıyla kurtarmayı sınamaz.

| Durum | İzlenecek yol |
|---|---|
| Özgün profil çalışıyor | Uygulamaları kapat. Ayrı diske tam yedek al. Yeni hedefe geri yükle ve doğrula. V3 plan sürümlerini, görüşmeleri ve laboratuvar bağlantılarını kurgusal vakalarla karşılaştır. |
| Profil geçici olarak açılamıyor | Özgün dosyaları ve yedekleri koru. Erişimi Windows'un desteklenen profil kurtarma süreciyle geri al. Yönetilen cihazda kurumun yetkili BT birimine başvur. |
| Elinde yalnız tam yedek var | Erişim sağlandığında önce `verify` çalıştır. Başarılı olursa `restore` ile ayrı bir hedef oluştur. Hata tek başına profil kaybını kanıtlamaz. Dosya bütünlüğü ve şema da kontrol edilir. |
| Elinde yalnız tek danışan yedeği var | [Menü 37](clients.md) ile okunabilirliğini kontrol et. V3 arşivini v3 dosyasına al. İşlem yeni danışan ve sürüm kimlikleri oluşturur. Mevcut danışana otomatik birleştirme yapılmaz. |
| Korunan içerik açılamıyor ve profil geri getirilemiyor | NutriCore v0.9.0 içinde bağımsız kurtarma yolu yoktur. Özgün dosyaları silme. PDF çıktısı sürümlü veritabanını geri oluşturamaz. |

### Kurtarma seçeneklerinin değerlendirmesi

Ayrı diskte tam yedek, uygulama verisinin kaybına karşı ilk seçenektir. Profil bağımlılığı sürer. Kurumun sistem ve profil yedekleme çözümünü ancak yetkili bir deneme ortamında geri yükleme ve içerik doğrulaması başarılı olursa kurtarma planına dahil et.

Profil bağımsızlığı gerekirse ileride ayrı bir taşınabilir yedek biçimi değerlendirilebilir. Böyle bir tasarım, erişim hâlâ varken açık kullanıcı onayıyla dışa aktarma, bağımsız anahtar yönetimi, bütünlük denetimi, ayrı hedefe geri yükleme ve kayıp anahtar senaryolarını kapsamalıdır. Bu özellik mevcut sürümde yoktur. Önceden erişilemez hale gelmiş yedekleri açmaz.

Tek danışan yedeği için `test_single_client_backup_unavailable_then_readable` okuma hatasını taklit eder. Başarısız içe aktarma kaynak ve yedek dosyalarını değiştirmez. Benzetim kaldırıldığında plan ve laboratuvar kayıtları yeni vaka sürümüne bağlanır. Gerçek profil kaybı bu testin kapsamı dışındadır.

[Taşınabilir yedek mimarisi](portable-backup.md) gelecek çalışma önerisidir. Mevcut yedekler için yukarıdaki profil koşulları geçerlidir.
