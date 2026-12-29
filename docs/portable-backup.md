# Parolalı taşınabilir danışan yedeği

## Masaüstünde deneme

**Yedekler → Kayıt bütünlüğü → Denetimi başlat** etkin danışan dosyasını salt okunur açar. SQLite bütünlüğü, şema, yabancı anahtarlar, tüm vaka sürümleri ve v3 çalışma kayıtlarının okunabilirliği denetlenir. Sonuç dosya sürümünü, danışan ve vaka sürümü sayılarını gösterir. Bu denetim yedeğin geri yüklenebildiğini veya klinik doğruluğu kanıtlamaz.

Denetim başarısız olursa diğer işlemlerin bitmesini bekle ve dosyayı oluşturan Windows profilinde tekrar dene. SQLite yardımcı dosyalarını silme. Sorun sürerse **Parolalı yedeği incele** veya **Günlük kopyaları incele** ile ayrı bir hedefe kurtarma seçeneklerini aç. Etkin dosya kendiliğinden değiştirilmez.

29 Aralık 2026 · Yalnız Windows, v1–v3 ve kurgusal eğitim kayıtları. Yeni deneme paketinde **Yedekler** ekranı bulunur. Kurulu eski kopya kendiliğinden güncellenmez. Deneme paketi ve kaynak koddan çalışan konsol farklı veri klasörleri kullanır.

### Parolalı dosya

1. **Parolalı yedek** sekmesinde uygulama veri klasörü dışında yeni bir `.ncb` dosyası seç. Diğer NutriCore pencerelerini kapat. Kaydetmediğin taslaklar ve besin kataloğu yedeğe girmez.
2. Uzun, benzersiz parolanı iki kez gir. Parolayı ayrı sakla. Sıfırlama yoktur. **Yedek oluştur** seçeneği kayıtlı tüm danışanları aktarır ve çıktıyı yeniden okur. Bilgisayar kaybına karşı kopyayı güvenli ayrı bir ortamda sakla.
3. **Doğrula ve geri yükle** sekmesinde dosyayı seçip parolayı gir. Şema sürümü, danışan, vaka sürümü ve çalışma kaydı sayılarını kontrol et. Yalnız doğrulama yapmak istiyorsan burada durabilirsin.
4. Yeni bir `.sqlite3` hedefi seç. Parolayı yeniden gir ve aktarımı onayla. İçerik ilk doğrulamadan sonra değişmişse işlem durur. Yeni dosya hedef Windows profilinde açılıp doğrulanır. Etkin dosya değişmez. Önceden var olan dosyanın üzerine yazılmaz.

Masaüstü uygulaması yedek parolasını komut satırına, ayarlara veya teknik olay listesine yazmaz. Parola arayüz, yerel iletişim kanalı ve Python işlem belleğinden geçer. Bellekten kesin silinmesi garanti edilmez. Özgün hesabı kaybetmeden önce başka bir yetkili hesapta geri yüklemeyi dene.

### Günlük profil kopyaları

**Günlük kopyalar → Etkinleştir** ile açılır. Başlangıçta kapalıdır. Günün ilk başarılı masaüstü vaka, görüşme, plan veya laboratuvar kaydının ardından doğrulanmış bir SQLite kopyası alınır. Aynı günün sonraki kayıtları, konsol işlemleri veya uygulamanın kapalı olduğu günler için ek kopya alınmaz. Bu yüzden önemli bir değişikliğin ardından ayrıca parolalı yedek al.

Veri klasöründeki `daily` dizininde son yedi kayıt günü tutulur. Yeni kopya ve korumalı liste kaydedildikten sonra yalnız listede yer alan, içerik özeti değişmemiş eski dosya silinir. Kapatma mevcut kopyaları silmez. Kesintide listelenmeyen dosyalar kalabilir. Bir kopyayı geri almak için yeni bir `.sqlite3` yolu seçip ilgili satırda **Ayrı dosyaya çıkar** düğmesine bas. Günlük kopya aynı Windows profiline bağlıdır.

Günlük kopya alınamazsa kayıt başarılı kalır ve ayrıca uyarı gösterilir. Kaydı tekrar göndermeden önce **Kayıtlar** ekranını kontrol et. Teknik hata listesi saat ve sabit kodlardan oluşur. Son 20 olay tutulur ve uygulamayla birlikte kapanır.

## Konsolda deneme

Konsolda şifreleme bileşeni isteğe bağlıdır. Standart kurulumda mevcut profile bağlı yedekler çalışmaya devam eder.

1. Python 3.13 proje ortamında `.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-portable.txt` çalıştır. Diğer NutriCore pencerelerini kapat.
2. Yerel terminalde `.\.venv\Scripts\python.exe -B main.py` ile **37 → 10** seç. **1** mevcut danışan dosyasındaki tüm danışanları ve kayıtlı geçmişi dışa aktarır. Veri klasörü dışında yeni bir `.ncb` dosyasının tam yolunu gir. Onaydan sonra uzun, benzersiz parolanı iki kez gir. Parolayı ayrı sakla. Sıfırlama yoktur.
3. **2** dosyayı doğrular ve kayıt sayılarını gösterir. **3** sayıları gösterdikten sonra onay ister. Onayla birlikte arşiv yeniden okunur. İlk okumayla içerik eşleşirse yeni bir `.sqlite3` dosyasına yazılır. Hedef profil bu dosyayı yeniden açabilmelidir. Mevcut dosyalar değiştirilmez. Etkin veritabanına geçiş yapılmaz.
4. Özgün profili kaybetmeden önce ayrı hesapta geri yüklemeyi doğrula. Yalnız yedek oluşturuldu mesajına güvenme. Besin kataloğu ve kaydedilmemiş oturumlar kapsam dışıdır. Bağımsız güvenlik incelemesi ve kararlı biçim taahhüdü yoktur.

Konsolun kabul koşulları yanlış parola, iptal ve geçersiz hedefte işlem yapılmaması, doğrulanan içerikle geri okunan tüm kimlik ve kayıtların eşleşmesi ve kaynak dosyanın değişmemesidir. Aşağıdaki daha geniş tasarım ve önceki prototip ölçümleri gelecekteki kapsamı da içerir.

## Karar ve sınır

Özgün Windows hesabı kayıtları hâlâ okuyabiliyorken kullanıcının açık onayıyla taşınabilir bir yedek oluşturulması öneriliyor. Hedef Windows hesabında parola ile açılan kayıtlar o hesabın DPAPI korumasıyla yeni bir danışan dosyasına yazılacak. Etkin dosya otomatik değişmeyecek. Parola kaybolursa taşınabilir yedeğin parola sıfırlama yolu olmayacak. Özgün kayıtlar hâlâ okunabiliyorsa yeni yedek alınabilecek.

[Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) kullanıcı kapsamındaki veriyi genellikle aynı kullanıcı ve bilgisayarda açar. SQLite dosyasını ayrıca parolayla şifrelemek içindeki eski DPAPI korumasını kaldırmaz. Bu nedenle dışa aktarım [mevcut doğrulama](../app/database/client_schema.py) üzerinden okunan mantıksal kayıtları kullanacak. Önceden erişilemez hale gelmiş dosyalar bu yöntemle kurtarılamaz.

## Kapsam ve veri sözleşmesi

İlk tasarım çevrimdışı tam danışan yedeğini kapsar. Yedek biçiminin sürümü ile SQLite şema sürümü bağımsızdır. Kaynak v1, v2 veya v3 ise hedef de aynı şemayı kullanır. Yeni SQL tablosu veya otomatik şema geçişi gerekmez.

| Kaynak | Taşınacak içerik | Doğrulama |
|---|---|---|
| v1 | Danışan kimliği ve tek vaka | Kimlik benzersiz, vaka geçerli |
| v2 | Danışanlar ve tüm vaka sürümleri | Özgün kimlikler, danışan sırası ve 1’den başlayan kesintisiz sürümler korunur |
| v3 | V2 içeriği ile tüm plan, öğün, kayıtlı taslak ve laboratuvar satırları | Sahip, vaka bağlantısı, kayıt ve seri kimlikleri, sürüm, tarih, kaynak ve önceki ölçüm bağlantıları korunur |

Her danışan için vaka geçmişi önce, çalışma kayıtları kendi eklenme sırasıyla sonra gelir. Aynı etiketli danışanlar birleştirilmez. Aynı günün eski düzeltmeleri, önceki plan sürümleri, saklanan hedefler, besin değerleri, eksik katkılar ve gerçek sıfır taşınır. Sayısal hassasiyet için mevcut Pydantic JSON gösterimi kullanılır. Arşivdeki şema tanımı veya SQL komutu çalıştırılmaz.

Besin kataloğu, bağımsız tarif kitaplığı, PDF dosyaları, eski yedek dizini ve kaydedilmemiş ekran girdileri kapsam dışıdır. Planın kendi besin ve tarif bilgileri korunur. Geri yüklerken katalogdan yeniden hesaplama yapılmaz. Farklı katalogdaki aynı sayısal tarif kimliği kaynak eşleşmesinin kanıtı sayılmaz.

## Dosya koruması

Şifreleme bağımlılıkları [isteğe bağlı kurulum listesinde](../requirements-portable.txt) sabitlenir. Windows 11 ve Python 3.13 üzerinde aşağıdaki bileşen denemesi yapıldı.

- Parola, yerel etkileşimli terminalde gizli girilir ve dışa aktarımda iki kez doğrulanır. Güvenli giriş sağlanamıyorsa işlem durur. Parola komut satırına, ortam değişkenine, günlüğe veya yedeğe yazılmaz. UTF-8 kullanılır, boşluklar sessizce silinmez. Uzun ve benzersiz bir parola seçilir ve yedekten ayrı saklanır.
- [libsodium parola türetme](https://doc.libsodium.org/password_hashing/default_phf) ve [PyNaCl](https://pynacl.readthedocs.io/en/latest/password_hashing/) üzerinden Argon2id 1.3 adaydır. Her dışa aktarım için yeni rastgele tuz üretilir. İlk ölçüm adayı 256 MiB bellek kullanan MODERATE profilidir. Biçim sürümü yayımlanmadan önce sayısal parametreler sabitlenir. Okuyucu yalnız tanıdığı profili kabul eder. Dosyadan gelen sınırsız bellek veya işlem maliyeti uygulanmaz.
- [libsodium secretstream](https://doc.libsodium.org/secret-key_cryptography/secretstream) ile XChaCha20-Poly1305 doğrulamalı şifreleme önerilir. Her yedekte kütüphane yeni akış başlığı üretir. Açık başlık yalnız biçim imzası, sürüm, parametre profili, tuz ve akış başlığını içerir. Başlığın baytları her parçada ek doğrulama verisidir. Dosya boyutu görünür kalır.
- İlk şifreli parça kaynak şemasını ve veri modeli sürümünü taşır. Uzunlukları sınırlı kayıt parçalarını danışan, vaka ve çalışma kaydı sayılarını içeren tek bir TAG_FINAL parçası izler. Sonrasında başka bayt kabul edilmez. Eksik, sırası değişmiş veya yinelenmiş parçalar reddedilir. Dosya, kayıt ve toplam bellek sınırları biçim sürümüyle belgelenir. Sınır aşımında kayıt atlanmaz.
- Düz metin ara dosyası oluşturulmaz. Parola ve çözülmüş içerik yalnız işlem süresince bellekte tutulur. Python nesnelerinin bellekten kesin silinmesi garanti edilmez. Bu tasarım ele geçirilmiş bir oturuma, unutulan parolaya ya da geçerli eski yedeğin daha yeni bir yedek yerine sunulmasına karşı güvence vermez.

## İşlem sırası

1. **Dışa aktarım.** Konsol ve masaüstü kapalıyken [bakım aracının](../app/services/client_maintenance.py) ayrı bir işlemi kaynak ve yeni hedef yollarını denetler. Kaynak salt okunur tek SQLite işlemi içinde açılır. Şema, bütünlük, yabancı anahtarlar, DPAPI içerikleri ve tüm bağlantılar doğrulanır. Bir kayıt bile açılamıyorsa işlem durur.
2. **Yedeği doğrulama.** Hedef dizinde yalnız kullanıcıya açık, benzersiz bir geçici dosyaya şifreli akış yazılır. Dosya kapatılıp yeniden okunur. Çözülmüş kayıtlar kaynakla sıra ve içerik bakımından karşılaştırılır. Yalnız eşleşirse aynı dizinde mevcut dosyayı ezmeyen atomik ad değişikliğiyle yayımlanır.
3. **Hedef profilde ön kontrol.** Yalnız doğrulama işlemi veritabanı oluşturmaz. Biçim, parola, son parça, kayıt sayıları ve ilişkiler kontrol edilir. Kullanıcıya şema ve sayılar gösterilir. Geri yükleme yeniden doğrulama yapar. Yanlış parola ve içerik doğrulama hatasında kayıt ayrıntıları gösterilmez.
4. **Yeni veritabanı.** Tüm akış doğrulandıktan sonra ayrı geçici SQLite dosyasında tek yazma işlemi açılır. Yerel şema tanımları kullanılır. Özgün kimliklerle kayıtlar hedef kullanıcının DPAPI korumasına alınır. İlk uygulamada belleğe sığan doğrulanmış veri modeli kullanılacak. Akışla şifreleme tek başına toplam bellek tüketimini sınırlamaz.
5. **Son kontrol.** Dosya yeniden açılır. `check_schema` ve `verify_contents` çalıştırılır. Tüm mantıksal kayıtlar arşivle karşılaştırılır. Başarıda yeni hedef yayımlanır. Hata, iptal veya disk doluluğunda etkin dosya, kaynak ve yedek korunur. Yalnız işlem tarafından oluşturulan geçici çıktılar temizlenir. Yarım dosyalar başarı olarak sunulmaz.

### Mevcut kodla bağlantı

[clients.restore_history](../app/database/clients.py) ve [import_records](../app/database/workspace.py) tek danışan kopyasına yeni kimlikler verir. Tam geri yükleme için özgün kimlikleri doğrulayarak yazan ayrı bir yol gerekir. `append_revision` bugün yeni UUID üretir. Kimlik koruma desteği eklenirse olağan kaydetme davranışı değişmemeli. V3 satırlarında mevcut `insert` ve `read_all` kontrolleri korunmalı.

Her `case_id` kendi danışanının sürümüne bağlanmalı. `source_id` varsa aynı danışanın önceki plan veya öğün kaydına, `prior_id` varsa önceki laboratuvar kaydına çözülmeli. [Laboratuvar karşılaştırma koşulları](../app/services/workspace.py) ve saklanan önceki değer ile tarih eşleşmeli. Kopuk bağlantı sessizce boşaltılmaz. Geçersiz veri ve desteklenmeyen model sürümü işlemi durdurur.

## Uygulama öncesi kabul planı

| Deneme | Beklenen sonuç |
|---|---|
| V1, v2, v3 için ayrı kurgusal dosyalar, boş arşiv ve aynı adlı iki danışan | Geri yüklenen şema, sıra, kimlikler ve tüm kayıtlar eşleşir |
| İki ayrı yetkili Windows test hesabı | A hesabında oluşturulan yedek B hesabında parolayla açılır. B hesabında yeniden başlatma sonrasında tüm içerik okunur. Yalnız LOCALAPPDATA değiştirmek yeterli değildir |
| Yanlış parola, değiştirilmiş başlık, eksik son parça, artan bayt, sınır aşımı | Yeni hedef yayımlanmaz, kaynaklar değişmez |
| Kırık bağlantı, yanlış sahip, eksik sürüm, uyuşmayan laboratuvar geçmişi | Tüm aktarım reddedilir |
| Mevcut hedef, eşzamanlı hedef oluşturma, disk doluluğu, iptal, DPAPI okuma veya yazma hatası | Var olan dosyalar korunur. Açık içerik geçici dosyaya düşmez |
| [100 görüşme ve 1.000 kayıt](client-workspace.md), katalog yok | Eski sürümler, hedefler, ondalık değerler ve raporlar eşleşir. Süre ve en yüksek bellek ölçülür |

Bu ölçütlerin yalnız aşağıda belirtilen alt kümesi sınandı. Yalnız kurgusal verilerle çalışılacak. Klinik doğrulama, hesaplama değişikliği ve v1.0.0 geliştirmesi kapsam dışıdır.

## Windows bileşen denemesi · 28 Aralık 2026

Windows 11 x64 (10.0.26300) ve CPython 3.13.16 üzerinde geçici dizine yalnız hazır ikili paketler kuruldu. PyNaCl 1.6.2, cffi 2.1.1 ve pycparser 3.12 kullanıldı. Üç ayrı Python süreci aynı denemeyi yaptı. Proje ortamına paket kurulmadı.

Her süreçte yeni rastgele tuz ve Türkçe karakter içeren kurgusal bir parola kullanıldı. PyNaCl Argon2id MODERATE için okunan değerler `opslimit=3` ve `memlimit=268435456` bayttı. Aynı parola ve tuz ile ikinci kez türetilen anahtar ilk anahtarla eşleşti. Her biri ayrı bir akış parçası olan 1.000 UTF-8 JSON kaydı toplam 2.495.890 bayttı. Salt deneme için üretilen kayıtlar benzer uzunlukta metinlerden oluştu. Son parça kayıt sayısını taşıdı.

| Ölçüm | 1 | 2 | 3 | Ortanca |
|---|---:|---:|---:|---:|
| İlk anahtar türetme (ms) | 324,09 | 324,14 | 331,62 | 324,14 |
| Yeniden türetme (ms) | 327,04 | 328,19 | 328,68 | 328,19 |
| Akış şifreleme (ms) | 6,09 | 6,20 | 6,14 | 6,14 |
| Akış açma ve içerik karşılaştırma (ms) | 6,18 | 6,46 | 6,28 | 6,28 |
| İlk türetme öncesi tepe bellek (MiB) | 19,17 | 19,07 | 19,07 | 19,07 |
| İlk türetme sonrası tepe bellek (MiB) | 275,73 | 275,64 | 275,63 | 275,64 |
| Süreç boyunca tepe bellek (MiB) | 280,96 | 281,43 | 282,85 | 281,43 |

Bellek ölçümü Windows [PeakWorkingSetSize](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters) sayacından alındı. Değerler ölçüm anına kadar sürecin gördüğü en yüksek çalışma kümesini gösterir. Uygulamanın toplam bellek gereksinimi ayrıca ölçülmeli.

Üç denemede de tüm kayıtlar aynı sırada ve bayt düzeyinde eşleşti. Yanlış parola, değiştirilmiş ek doğrulama verisi, eksik son parça, son parçadan sonra ek veri, yer değiştirmiş iki parça, yinelenen parça ve değiştirilmiş şifreli içerik kabul edilmedi. Son parçanın varlığını ve ardından veri gelmediğini deneme okuyucusu ayrıca denetledi.

**Karar.** Bu yapılandırma kurgusal verili prototip için adaydır. Bellek maliyeti nedeniyle ilk prototipte aynı anda tek yedek işlemi çalıştırılması önerilir. Deneme bellek içinde yapıldı. SQLite, DPAPI, dosya yazma, gerçek arşiv ayrıştırması ve hesaplar arası geri yükleme süreleri ölçülmedi. Sonuçlar kalıcı dosya biçimi veya güvenlik onayı değildir.

## Kurgusal dosya prototipi

[Python prototipi](../prototypes/portable.py) yalnız kendi sabit örneğini üretir ve doğrular. Uygulamanın SQLite dosyalarını açmaz. Gerçek kayıt aktarımı, farklı profil altında geri yükleme ve eski dosya biçimleriyle uyumluluk kapsam dışıdır.

### Yerel deneme

Proje kökünde PowerShell ile çalıştır. Örnek, ayrı bir sanal ortam ve benzersiz bir geçici klasör kullanır. Yalnız bu kullanıcıya açık, sabit bağlantı destekleyen bir konum seç. Parola için gerçek hesap parolalarını kullanma.

```powershell
$demo = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
$python = Join-Path $demo 'Scripts\python.exe'
$file = Join-Path $demo 'deneme.backup'
.\.venv\Scripts\python.exe -m venv $demo
if ($LASTEXITCODE) { throw 'Ortam oluşturulamadı' }
& $python -m pip install --only-binary=:all: -r requirements.txt -r prototypes/requirements.txt
if ($LASTEXITCODE) { throw 'Kurulum başarısız' }
& $python -B -m prototypes.portable create $file
if ($LASTEXITCODE) { throw 'Dosya oluşturulamadı' }
& $python -B -m prototypes.portable verify $file
if ($LASTEXITCODE) { throw 'Dosya doğrulanamadı' }
```

İki komut da parolayı terminalde gizli ister. Oluşturma sırasında iki giriş eşleşmelidir. Dosya doğrulandıktan sonra aynı dizinde sabit bağlantıyla yayımlanır. Hedef mevcutsa işlem durur. Geçici ad kaldırılır. Bu yöntem NTFS gibi sabit bağlantıları destekleyen dosya sistemleri gerektirir. Deneme ortamı ve örnek dosya yukarıdaki klasörde kalır.

### Deneme biçimi ve sınırları

Açık başlık `NC-DEMO`, birer bayt biçim ve profil numarası (ikisi de 1), rastgele tuz ve akış başlığından oluşur. Argon2id için işlem sınırı 3, bellek sınırı 256 MiB olarak sabittir. Her şifreli parça öncesinde büyük bayt sıralı dört baytlık uzunluk vardır. Açık başlığın tamamı her parçaya doğrulama verisi olarak bağlanır. Üst sınır dosya için 256 KiB, şifreli parça için 64 KiB'dir.

Beş parça sırasıyla model bilgisi, kurgusal vaka, plan, laboratuvar ve son sayımları taşır. Okuyucu beklenen etiketleri ve sabit örneğin her baytını karşılaştırır. Modelin JSON gösterimi değişirse eski deneme dosyası reddedilebilir. Bu biçim genel amaçlı arşiv sözleşmesi değildir.

[Prototip testleri](../prototypes/check_portable.py) isteğe bağlı bağımlılık gerektirir. Prototip ortamının Python yorumlayıcısıyla AGENTS.md içindeki korumalı pytest komutuna `prototypes/check_portable.py` argümanını ekle. Standart testler ayrıca çalıştırılır.

## Kurgusal v3 veritabanı denemesi

[portable_v3.py](../app/services/portable_v3.py) konsol ve kurgusal hesap denemelerinin ortak aktarım kodudur. Önceki `create` ve `verify` komutları yalnız sabit örneği işler.

- `export(source, target, password)` v3 kaynağını salt okunur tek SQLite işleminde doğrular. Danışanların eklenme sırasını, vaka kimliklerini ve her danışanın çalışma kayıtlarını korur. Parolalı geçici dosyayı tekrar açıp kaynakla karşılaştırır.
- `read(path, password)` tüm şifreli akışı ve son sayımları doğrular. Vaka sahipliği, seri sırası, plan kaynağı ve laboratuvarın önceki ölçüm bağlantıları ilgili danışan içinde denetlenir. Kaynağın yanlış türde, eksik veya ileriye dönük olması reddedilir.
- `restore(source, target, password)` yalnız doğrulanmış arşivden ayrı bir SQLite dosyası oluşturur. Şema yerel v3 tanımından kurulur. Özgün kimlikler korunurken içerik çalışan Windows hesabında DPAPI ile yeniden korunur. Dosya kapatılıp yeniden okunur. Kayıtlar eşleşince Windows'ta geçici dosya hedef adına taşınır. Mevcut hedefin üzerine yazılmaz.

Deneme biçimi `NC-V3-TEST` imzası, biçim 1 ve profil 1 ile ayrılır. İlk şifreli parça model tanımıdır. Her danışana bir parça ayrılır. Son parça danışan, vaka sürümü ve çalışma kaydı sayılarını taşır. Sınırlar 256 danışan, şifreli parça başına 8 MiB ve toplam 32 MiB'dir. Bunlar işlem belleği sınırı değildir. Dışa aktarımda kaynak modelleri, arşiv yeniden doğrulanmadan önce serbest bırakılır. Geri yüklemede içerik karşılaştırması için modeller bellekte tutulur. Pydantic JSON gösterimi değişirse deneme dosyası reddedilebilir.

### Tekrarlanabilir deneme

[check_v3.py](../prototypes/check_v3.py) kendi geçici veritabanını oluşturur. Yukarıdaki ayrı sanal ortamda, AGENTS.md içindeki korumalı pytest komutunun yorumlayıcısını `$python` ile değiştir ve pytest argümanlarına `prototypes/check_portable.py` ile `prototypes/check_v3.py` ekle. Ana test paketi ayrıca çalışır.

Aynı adlı iki danışan, 101 vaka sürümü, 900 plan sürümü ve 100 laboratuvar kaydı sınanır. Test, kaynak ve geri yüklenen dosyanın mantıksal içeriklerini ve uzun geçmişli danışanın raporunu karşılaştırır. Yanlış parola, kesinti, geçersiz bağlantılar, yanlış sayım, DPAPI yazma hatası, boş arşiv, boyut sınırı ve dolu hedef için ayrı kontroller vardır. Farklı Windows hesapları, gerçek kullanıcı erişim izinleri, v1 ve v2 dosyaları ile bağımsız güvenlik incelemesi kapsam dışındadır.

## Windows hesapları arasında aktarım provası

[Deneme aracı](../prototypes/profile_trial.py) yalnız [kurgusal veri üreticisinin](../prototypes/synthetic_v3.py) hazırladığı verilerle çalışır. Etkin danışan veritabanını seçmez. İşlem bitince geçici SQLite dosyalarını temizler. İki hesaplı denemede yalnız parolalı deneme yedeği seçilen konumda kalır.

Her yetkili test hesabında aynı proje sürümüyle ve yukarıdaki ayrı Python ortamıyla çalış. Her hesap kendi sanal ortamını kullanır. Komutlarda `$python` o ortamdaki Python 3.13 yorumlayıcısıdır. PowerShell'i proje kökünde aç.

### Tek hesapta hızlı kontrol

```powershell
& $python -B -m prototypes.profile_trial rehearse
if ($LASTEXITCODE) { throw 'Prova başarısız' }
```

Bu mod rastgele geçici parola üretir. Aynı Windows hesabında yedek oluşturur, ayrı dizine geri yükler ve yeni bir Python sürecinde tekrar okur. Deneme 2 danışan, 101 vaka sürümü, 900 plan sürümü ve 100 laboratuvar kaydıyla geçti. Bu sonuç hesaplar arası doğrulamayı kapsamaz.

### İki ayrı test hesabı

1. **A hesabında** yalnız test için ayrılmış, erişimi sınırlı bir dizinde yeni dosya adı seç. Aşağıdaki yol örnektir. Deneme parolasını terminalde iki kez gir. Windows giriş parolanı kullanma.

```powershell
& $python -B -m prototypes.profile_trial send 'D:\DenemeA\aktarim.backup'
if ($LASTEXITCODE) { throw 'Deneme yedeği oluşturulamadı' }
```

2. Yalnız oluşan `aktarim.backup` dosyasını B hesabının erişebildiği korumalı test dizinine kopyala. Parolayı dosyadan ayrı tut. Kaynak veritabanını, profil dosyalarını veya sanal ortamı taşıma.
3. **B hesabında** ayrı bir Windows oturumu aç. Proje kökünden aşağıdaki komutu çalıştır ve deneme parolasını terminalde gir.

```powershell
& $python -B -m prototypes.profile_trial receive 'D:\DenemeB\aktarim.backup'
if ($LASTEXITCODE) { throw 'Hedef hesap doğrulanamadı' }
```

Araç, kaynak hesabın Windows güvenlik tanımlayıcısından (SID) her denemeye özel rastgele bir değerle özet üretir. Kurgusal vaka adındaki bu işaret arşiv içinde şifrelenir. Ham SID ve kullanıcı adı yazdırılmaz. İşaret yalnızca yanlışlıkla aynı hesapla deneme yapılmasını önler. Kimlik doğrulama veya yetkilendirme kanıtı değildir.

`receive` aynı SID ile çalıştırılırsa geri yükleme başlamadan durur. Farklı SID ile hedef hesabın DPAPI koruması altında geçici bir dosya oluşturur. Yeni Python süreci yedek parolasını almadan bu dosyadaki tüm geçmişin özetini yeniden hesaplar. İlk danışanın raporunda 100 görüşme, 100 planın dokuzuncu sürümü ve 100 laboratuvar sonucu aranır. Özet eşleşmesi ve sıfır çıkış kodu gereklidir. Bu işlem işletim sistemini yeniden başlatma denemesi değildir.

28 Aralık 2026’da kullanıcı, aynı bilgisayarda iki ayrı Windows hesabıyla yapılan denemenin başarılı olduğunu bildirdi. İkinci hesapta 2 danışan, 101 vaka sürümü ve 1.000 çalışma kaydı geri yüklendi. Araç yeni bir Python sürecinde kayıtları yeniden açıp içeriklerini karşılaştırdı.

Denemede bazı Python paketleri üst dizinin izinlerini devralmadı. Hedef hesaba yalıtılmış deneme ortamında okuma ve çalıştırma izni verildi. Kurgusal yedeğin parolası ayrı, erişimi sınırlı bir dosyadan okundu. Bu deneme elle parola girişini ve farklı bilgisayarlar arasında aktarımı kapsamadı. Otomatik test aynı hesap reddini ve yanlış parolayı denetler. Farklı hesap işaretini karar mantığını sınamak için taklit eder.

## Uygulama öncesi bütünlük incelemesi

28 Aralık 2026 · Kurgusal v3 prototipi

- Hesap provası önce arşivi okuyup hesap işaretini denetler. Geri yükleme arşivi yeniden doğrular ve ilk okumayla karşılaştırır. Aynı parola ve aynı sayılarla oluşturulmuş başka bir arşiv araya girerse SQLite hedefi açılmadan durur. Bu denetim ilk seçimden önce eski bir yedeğin sunulduğunu saptamaz.
- Aktarım, geri yükleme ve prova karşılaştırmalarında danışan sırasıyla birlikte Pydantic JSON gösterimi kontrol edilir. Böylece Python'da sayısal olarak eşit olan 50,0001 ve 50,00010 değerlerinin ondalık gösterimi değişirse fark edilir. Şifreli dosyaların baytlarının aynı olması beklenmez.
- V3 kaynak dosyasının kendisi sembolik bağlantıysa yol çözülmeden reddedilir. Testte bağlantı durumu benzetildi. Üst dizinlerin ve Windows erişim izinlerinin güvenilirliği ayrıca sağlanmalıdır.
- SQLite şeması kontrol edildikten sonra danışan sayısı aynı salt okunur işlem içinde sayılır. 256 sınırı aşıldığında vaka ve çalışma kayıtları yüklenmez. Tek danışanın çok büyük geçmişinde bellek tüketimi için ayrıca ölçüm gerekir.
- Dışa aktarımda da hedef adı ve SQLite yardımcı dosyaları son bağlantı kurulmadan hemen önce yeniden kontrol edilir. Diğer süreçlerin açtığı dosyalar silinmez. Bu kontrol tüm eşzamanlı dosya sistemi değişikliklerini engellemez. Çevrimdışı çalışma ve erişimi sınırlandırılmış hedef dizini koşulları sürer.

Bu inceleme bağımsız güvenlik denetimi değildir. Dağıtım ortamında dosya izinleri ve kaynak sınırları hâlâ açık konulardır.

## Büyük yedeklerde kaynak kullanımı

28 Aralık 2026 · Windows 11 x64, Python 3.13.16 ve PyNaCl 1.6.2

Dört kurgusal danışanın her biri için 100 vaka sürümü oluşturuldu. Her sürümde 65.536 ASCII karakterlik bir metin alanı ve aynı seriye ait 10 plan sürümü vardı. Toplam 400 vaka sürümü ve 4.000 plan kaydı işlendi. Her ölçümde veri üretimi, dışa aktarım ve geri yükleme ayrı Python süreçlerinde çalıştı. İki koşuda da şifreli dosya 28.973.330 bayttı. Kaynak SQLite dosyalarının boyutları sırasıyla 33.062.912 ve 33.017.856 bayttı.

| İşlem | Önceki tepe bellek | Yeni tepe bellek | Önceki süre | Yeni süre |
|---|---:|---:|---:|---:|
| Dışa aktarma ve yeniden doğrulama | 336,59 MiB | 311,06 MiB | 5,378 sn | 5,653 sn |
| Geri yükleme ve yeniden doğrulama | 289,72 MiB | 289,73 MiB | 9,152 sn | 9,321 sn |

Her yapılandırma için birer yerel ölçüm yapıldı. Windows PeakWorkingSetSize bütün sürecin tepe çalışma kümesini gösterir. Bu örnekte dışa aktarım 25,53 MiB daha düşük tepe belleğe ulaştı. Süreler biraz arttı. Bu sonuçlar bir hız veya bellek garantisi vermez.

### Uygulanan kontroller

1. SQLite kaynağında şema ve danışan sayısı doğrulandıktan sonra aynı salt okunur işlemde vaka ve çalışma kayıtlarının korumalı BLOB boyutları danışana göre toplanır. Prototipte tek danışan için 16 MiB, tüm danışanlar için 64 MiB üst sınırı vardır. Bu ayrı ön kontrol DPAPI ek yükünü de sayar. Boyut aşıldığında içerikler Python modellerine dönüştürülmez.
2. Dışa aktarımda anahtar türetme, kaynak modelleri belleğe alınmadan tamamlanır. Yeniden okuma için her danışanın JSON gösteriminin SHA-256 özeti sırasıyla saklanır. Bu geçici özetler dosyaya eklenmez. Şifreli akışın doğrulanması, bağlantı kontrolleri ve son sayımlar ayrıca yapılır.
3. 8 MiB şifreli parça ve 32 MiB arşiv sınırları yazmadan önce denetlenir. Parça maliyetine şifreleme ek yükü, toplam dosya maliyetine başlık ve uzunluk alanları dahildir. Okuyucu doğrulanmış parçaları modele çevirdikçe işlenen parçaları listeden çıkarır.
4. Sınır testleri küçük kurgusal dosyalarla eşikleri gerçek boyuta ve bir bayt altına ayarlar. Eşitlik kabul edilir. Aşımda hedef yayımlanmaz. Yeniden okumada danışan sırası değişirse dışa aktarım reddedilir.

Bu sınırlar RAM kotası değildir. Çok sayıda küçük kaydın Python nesnelerine dönüşmesi farklı bellek gerektirebilir. Ölçümler tek işlem içindir. Eşzamanlı dışa aktarımlar, düşük bellekli makineler ve farklı Windows hesapları bu ölçüme dahil değildir.

## Düşük bellek ve eşzamanlı dosya oluşturma

28 Aralık 2026 · Windows 11 x64 · Kurgusal v3 prototipi

[Kaynak testleri](../prototypes/check_v3.py) [ayrı Python süreçlerinde](../prototypes/resource_worker.py) çalışır. SQLite bağlantıları testin geçici diziniyle sınırlandırılır. Prototip test komutunda yalnız bu grubu çalıştırmak için pytest argümanlarına `-k "low_commit or concurrent_publication or mid_operation"` eklenebilir.

- **Bellek sınırı.** Windows [Job Object işlem bellek sınırı](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information) yalnız test alt sürecine 160 MiB taahhüt edilmiş sanal bellek sınırı uygular. Bu değer fiziksel RAM ölçümü değildir. 256 MiB isteyen Argon2id işlemi dışa aktarmada ve geri yüklemede tamamlanamadı. Prototip anahtar türetme hatasını ayrı bildirir. Parametreleri düşürmez ve parola hakkında sonuç çıkarmaz. Kaynaklar aynı kaldı, hedef oluşmadı.
- **Yarıda kesilme.** İlk şifreli parça yazıldıktan sonra ve geri yüklemede ilk çalışma kaydı eklendikten sonra Python MemoryError hatası benzetildi. Geçici çıktılar temizlendi. Aynı hedefte yeniden deneme ve içerik karşılaştırması geçti.
- **Aynı hedef.** İki ayrı süreç farklı kurgusal kaynaklarla aynı hedefe yönlendirildi. Her ikisi de son yol kontrolünü geçtikten sonra hedef adına taşıma noktasında eşzamanlandı. Hem dışa aktarmada hem geri yüklemede tek süreç hedef oluşturdu. Diğer süreç mevcut dosya hatası aldı. Hedefin tüm geçmişi kazanan sürecin kaynağıyla eşleşti.

Bu denemeler işletim sisteminin zorla işlem sonlandırmasını, elektrik kesintisini, ağ dosya sistemlerini veya iki ayrı Windows hesabını kapsamaz. Eşzamanlı deneme yayınlama yarışını sınar. Süreçlerin bellek kullanımını ortak bir toplamla sınırlamaz.

## Disk doluluğu ve kesintiden dönüş

Kurgusal v3 aktarımında doğrulanmış dosya Windows'ta [os.rename](https://docs.python.org/3.13/library/os.html#os.rename) ile hedef adına taşınır. Var olan dosyanın üzerine yazılmaz. İşlem hedefle aynı dizinde oluşturulmuş geçici bir alt klasörde çalışır. Önceki sabit örnek komutları bu değişikliğin kapsamı dışındadır.

| Deneme | Gözlenen sonuç |
|---|---|
| Dışa aktarmada diske eşitleme sırasında ENOSPC benzetimi | Geçici çıktı temizlendi. Kaynak korundu. Yeni deneme başarıyla tamamlandı. |
| Geri yüklemede geçici SQLite dosyasının büyümesini [max_page_count](https://sqlite.org/pragma.html#pragma_max_page_count) ile sınırlama | SQLite gerçek SQLITE_FULL hatası verdi. Kaynak ve yedek değişmedi. Sınır kaldırılınca aynı hedefte işlem tamamlandı. |
| Yazma sırasında test alt sürecini normal temizliği atlayarak sonlandırma | Son hedef oluşmadı. Geçici klasör kalabildi. Yeniden deneme özgün kaynaktan yapıldı. |
| Dosya son adını aldıktan hemen sonra test sürecini sonlandırma | Son hedef tüm kayıtları içerdi. Eski adla ikinci bir dosya kalmadı. Aynı ada tekrar yazma reddedildi. |

**Kesintiden sonra** kaynak ve yedeği koru. Son hedef varsa içeriğini doğrulamadan kullanma. Başarılı doğrulama olmadan etkin dosyanın yerine koyma. Hedef oluşmadıysa yazma alanını kontrol et ve işlemi özgün kaynaktan yeniden başlat. `.nutricore-partial-` ile başlayan klasörlerdeki dosyaları geri yükleme kaynağı olarak kullanma. Başka bir sürecin çalışması sürebileceğinden bu klasörler otomatik olarak taranmaz veya silinmez.

[Deneme kodu](../prototypes/check_v3.py) Windows üzerinde geçici kurgusal dosyalarla çalışır. Fiziksel diski doldurma, elektrik kesintisi, ağ depolaması, donanım arızası ve işletim sistemi çökmesi sınanmadı.

## Windows dosya kilidi

Deneme aracı erişim hatasında açık dosyaları ve klasör izinlerini kontrol etmeni ister. Yeniden denemeden önce hedefin oluşup oluşmadığını kontrol et. Var olan dosyayı silme.

Otomatik test, son adı verme sırasında geçici dosyayı ikinci bir okuma tanıtıcısıyla açık tutar. Kilit kalkınca aynı hedefe yeniden dener ve geri yüklenen içeriği kaynakla karşılaştırır. Test aynı süreçte çalışır ve farklı hesapların klasör izinlerini sınamaz.

## Kurulum provası

Windows ve Python 3.13 üzerinde [kurulum testini](../prototypes/check_install.py) çalıştırmak için AGENTS.md içindeki korumalı pytest komutunun argümanlarına `prototypes/check_install.py` ekle. pip, requirements.txt dosyasındaki sabit sürümleri geçici dizine kurar. Paket dizinine veya pip önbelleğine erişim gerekir.

Test iki yeni dizinde aynı uygulama kodunu hazırlar. Dosyaların hedef klasörün izinlerini devralması için paketleri yeni dosyalara kopyalar ve izin devrini denetler. Hedef klasörün izinleri ayrıca değerlendirilmelidir. Alt süreçler sistem paketlerini yüklemeden çalışır. İlk süreç masaüstü özetini hesaplar ve kurgusal bir kayıt oluşturur. İkinci kurulumda Pydantic giriş dosyası eksikken hata beklenir. Dosya geri konduğunda kayıt yeniden okunur. Her iki denemede de SQLite dosyası ilk haliyle karşılaştırılır.

İki hesaplı ek kontrol için kaynak profilin geçici dizininde kurgusal bir işaret dosyası hazırlanır. Aynı içerik Windows DPAPI ile korunur ve kaynakta yeniden açılarak doğrulanır. Hedef hesap paylaşılan korumalı örneği okuyabilmeli, kendi DPAPI denemesini açabilmeli ve kaynak hesabın örneğini açamamalıdır. Kaynak işaret dosyası için erişim reddi beklenir. Dosyanın bulunamaması başarı sayılmaz. Gerçek danışan dosyaları kullanılmaz.

28 Aralık 2026’da kullanıcı ikinci Windows hesabındaki kurulum provasının geçtiğini doğruladı. İkinci hesap kendi kurgusal kaydını oluşturup yeniden okuyabildi. Windows kaynak profilin işaret dosyasına erişimi reddetti. İkinci hesap kendi DPAPI örneğini açabildi, kaynak hesabın koruduğu örneği açamadı. Test yalnızca Windows erişim reddi kodunu (5) kabul eder. Kilitli, eksik veya okunabilir bir işaret dosyası testi geçemez.

Bu prova mevcut Python yorumlayıcısını kullanır. Tauri kurulum paketi, ilk grafik ekran, farklı sürümler arası veri geçişi ve klinik doğrulama kapsam dışındadır.
