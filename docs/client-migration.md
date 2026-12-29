# Danışan dosyasının çevrimdışı bakımı

Bu işlemler yalnız kurgusal vakalar içindir. V2 isteğe bağlıdır. Uygulama sürümü v0.9.0 kalır. V1 kopya kaydetmeyi destekler. V2 aynı danışan kimliği altında vaka sürümlerini saklar. V3 ayrıca [plan, öğün, taslak ve laboratuvar geçmişini](client-workspace.md) saklar ve yedekler.

## Masaüstünde v3 kopyası hazırlama

1. Açık taslakları gözden geçir. Yalnız kaydedilmiş veriler aktarılır. Diğer NutriCore pencerelerini ve dosyayı kullanan süreçleri kapat.
2. **Yedekler → Kayıt bütünlüğü → Denetimi başlat** yolunu izle. Etkin dosya v1 veya v2 ise geçiş formu görünür. V3 için geçiş gerekmez.
3. Veri klasörünün dışında iki farklı, henüz var olmayan `.sqlite3` dosyası seç. İlk hedef özgün sürümün yedeği, ikinci hedef v3 kopyasıdır. İki dosya da aynı Windows profiline bağlıdır. Başka bir profil için [parolalı yedek](portable-backup.md) kullan.
4. **Yedek ve v3 kopyası oluştur** işlemini onayla. V1 geçişinde v3 hedefinin bulunduğu diskte geçici v2 dosyası, ara yedeği, v3 ve işlem günlükleri için de alan gerekir. Denetimden sonra kaynak değiştiyse yeniden denetle.
5. Başarı mesajındaki danışan ve sürüm sayılarını kontrol et. Kaynak etkin kalır. Uygulamada daha sonra yapılan değişiklikler ayrı v3 kopyasına işlenmez. Geçişi etkinleştirme bu ekranın kapsamı dışındadır.

İşlem kesilirse özgün sürüm yedeği hedefte kalabilir. Herhangi bir kısmi dosyayı kullanma. Kaynağı yeniden denetle ve yeni hedefler seç. Özgün dosya etkin kaldığı için bu aşamada geri dönüş için dosya değişimi gerekmez.

## Komut satırında ön hazırlık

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

`migrate` ve `workspace` yalnız ayrı dosya hazırlar. Özgün dosyayı, yedeği ve eski uygulamayı koru. Uygulama ile kurulum denemesi farklı veri dizinleri kullanabilir. Etkin dosya yolunu doğru profilden seç.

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

## Çevrimdışı etkinleştirme

Tüm NutriCore pencerelerini ve dosyayı kullanan işlemleri kapat. Aşağıdaki örnekte ilk yol değiştirilecek etkin kurgusal dosya, ikinci yol masaüstünde veya komut satırında hazırlanmış boş çalışma geçmişli v3 adayı, üçüncü yol yeni tam yedektir. Yerel form taslakları SQLite dosyasının dışındadır. Gerekli düzenlemeleri geçişten önce kaydet. Geçişi hazırladıktan sonra vaka geçmişi değiştiyse yeniden hazırla.

```powershell
$python = '.\.venv\Scripts\python.exe'
$active = 'D:\Egitim\Kaynak\clients.sqlite3'
$candidate = 'D:\Egitim\Calisma\clients.sqlite3'
$before = 'E:\Korumali\etkinlestirme-oncesi.sqlite3'
& $python -B -m app.services.client_maintenance activate $active $candidate $before
if ($LASTEXITCODE -ne 0) { throw 'Önizleme başarısız' }
```

Önizleme dosyaları değiştirmez. Danışan ve vaka sürümü sayıları aynı kalmalıdır. Doğru dosyaları seçtiğini kontrol ettikten sonra uygulamak için aşağıdaki komutu kullan.

```powershell
& $python -B -m app.services.client_maintenance activate $active $candidate $before --apply
if ($LASTEXITCODE -ne 0) { throw 'Etkin dosyayı ve yedeği denetle' }
```

Etkin dosyanın yolu aynı kalır. Uygulama öncesinde yeni yedek alınır ve doğrulanır. Bir SQL hatasında işlem geri alınır. Son kontrol için dosya tekrar açılır. **Geçiş uygulandı ancak son denetim başarısız** mesajı alırsan komutu tekrarlama. Dosyaları koru, etkin dosyayı ve yedeği ayrı ayrı `verify` ile denetle. İşlem kesilirse SQLite yardımcı dosyalarını silme.

## Eski sürüme çevrimdışı dönüş

Etkinleştirme öncesi yedeği aday olarak seç. Yeni bir hedefte mevcut v3 dosyasının tüm geçmişini koru. Önce sayıları incele.

```powershell
$fullV3 = 'E:\Korumali\donus-oncesi-v3.sqlite3'
& $python -B -m app.services.client_maintenance rollback $active $before $fullV3
if ($LASTEXITCODE -ne 0) { throw 'Geri dönüş önizlemesi başarısız' }
```

Yeni kayıt yoksa aşağıdaki komutla geri dönülebilir.

```powershell
& $python -B -m app.services.client_maintenance rollback $active $before $fullV3 --apply
if ($LASTEXITCODE -ne 0) { throw 'Etkin dosyayı ve yedeği denetle' }
```

Yeni danışan, vaka sürümü veya çalışma kaydı varsa uygulama durur. Bunların yalnızca yeni tam v3 yedeğinde kalmasını bilinçli olarak kabul ediyorsan geri dönüş komutuna `--archive-newer` ekle. Eski sürümde bu veriler görünmez. Eski kayıtlar güncel geçmişle eşleşmiyorsa veya boş bir yedeğe dönmek kayıtları kaldıracaksa bu seçenekle de geçiş yapılmaz. Dosyalar otomatik birleştirilmez.

## Geçiş sırasında ani kapanma

`clients.sqlite3-journal` kaldıysa normal geçiş komutları durur. Yardımcı dosyaları elle silme. Uygulamaları kapat ve tüm dosyaları birlikte koru. Aşağıdaki komutu yalnız kesilmiş bir geçişten sonra, aynı işlemde oluşturulan tam yedekle kullan. Etkinleştirme kesildiyse `$before`, geri dönüş kesildiyse `$fullV3` kullanılır.

```powershell
& $python -B -m app.services.client_maintenance recover-journal $active $before --apply
if ($LASTEXITCODE -ne 0) { throw 'İşlem günlüğü doğrulanamadı. Dosyaları koru.' }
```

Bu adım SQLite'ın kendi kurtarma mekanizmasını çalıştırabilir. Etkin dosyayı yedekten kopyalamaz. SQLite kurtarmasından sonra içerik işlem öncesi yedekle eşleşirse sürüm numarası aynı değerle yazılır ve SQLite günlüğü kapatır. WAL veya SHM bulunan dosyalarda çalışmaz. Başarıdan sonra yeni yedek yolu seçerek geçiş önizlemesini tekrarla. İçerik farklıysa işlemi zorlamadan dur.

## Tam yedeği ayrı dosyaya çıkarma

```powershell
$full = 'E:\Korumali\tam-v2.sqlite3'
& $python -B -m app.services.client_maintenance backup $output $full
if ($LASTEXITCODE -ne 0) { throw 'Tam yedek başarısız' }
& $python -B -m app.services.client_maintenance restore $full 'D:\Egitim\Deneme\clients.sqlite3'
if ($LASTEXITCODE -ne 0) { throw 'Geri yükleme başarısız' }
```

V3 için önceki örnekteki $output yerine $v3 ve yeni hedef adları kullan. Tam geri yükleme aynı şemayı, danışan kimliklerini ve tüm vaka sürümlerini korur. V1 yedeğini incelemek için `restore` ile farklı, boş bir hedefe çıkar. Yeni v2 kayıtları v1 yedeğinde bulunmaz. `restore` dosya sürümünü değiştirmez. Etkin v3 dosyasından eski sürüme dönüş için yukarıdaki `rollback` adımlarını kullan.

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
