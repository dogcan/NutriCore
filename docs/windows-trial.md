# Windows deneme paketi

GitHub’ın geçici Windows makinesinde `prototypes/check_accounts.py` paketli Python ile kurgusal bir yedeği ikinci bir standart kullanıcıya aktarır. İlk hesabın DPAPI örneğinin açılamadığını ve geri yüklenen kayıtların yeni süreçte aynı içerikle okunabildiğini sınar. Hesap deneme sonunda kaldırılır. Yerel çalıştırma aynı hesapta prova yapar. Bu sınama kurulu arayüzde dosya seçimini kapsamaz.

Yedekler ekranının kullanımını [taşınabilir ve günlük yedek kılavuzu](portable-backup.md) açıklar. Yeni paket PyNaCl bağımlılıklarını içerir. Aynı 0.9.0 numarasını taşıyan daha eski denemelerde bu ekran bulunmayabilir. Paket imzasızdır.

## Otomatik denetim

[Windows iş akışı](../.github/workflows/windows.yml) push ve pull request olaylarında çalışır. Kod yayımlamaz. Python testleri geçici profil ve SQLite yol korumasıyla çalışır. Depo kökünde `.\.venv\Scripts\python.exe -B scripts/guarded_tests.py` aynı korumayla ana paketi çalıştırır. Korumayı alt süreçlere ayrıca uygulamak gerekir.

Masaüstü işi arayüzü derler, Playwright ve Rust testlerini çalıştırır, imzasız deneme paketini üretir ve taşınmış kopyayı denetler. [Kurulum testi](../prototypes/check_installer.py) yalnız geçici GitHub Windows makinesinde çalışır. İki kurulumda da güncel Tauri kabuğu kullanılır. İlk paket Git geçmişindeki 0.8.0 Python kodunu içerir. Test kurgusal kayıt oluşturur, güncel paketi aynı dizine kurar, kayıtları karşılaştırır ve kaldırma sonrasında SQLite dosyasının değişmediğini sınar. Bu kontrol, yayımlanmış bir 0.8.0 kurulum dosyasından geçişi veya kullanıcının grafik ekranındaki işlemleri kapsamaz.

Yalnız kurgusal kayıtlarla yerel deneme içindir. Geliştirme sırasında kullanılan Python ortamı ve varsayılan Tauri ayarları korunur. Deneme derlemesi kendi dizinindeki `runtime/python.exe` dosyasını çağırır. Python işleminin veri kökü `%LOCALAPPDATA%\NutriCoreTrial\NutriCore` olur. Uygulamaya gerçek kayıt aktarma.

## Hazırlama

Windows x64, CPython 3.13, projenin mevcut Node ve Rust araçları ile WebView2 gerekir. Proje kökünde çalıştır. Hazırlık komutu mevcut çalışma klasörünü ezmez. Yeniden derlemeden önce eski `desktop/src-tauri/target/trial/runtime` dizinini derleme alanı dışında arşivle. Paketlemede temiz bir derleme alanı kullan.

```powershell
.\.venv\Scripts\python.exe -B prototypes\prepare_trial.py
if ($LASTEXITCODE) { throw 'Python hazırlığı başarısız' }
Push-Location desktop
try {
    .\node_modules\.bin\tauri.cmd build --config src-tauri/tauri.trial.conf.json --features trial-runtime --bundles nsis --ci -- --locked
    if ($LASTEXITCODE) { throw 'Paket oluşturulamadı' }
} finally { Pop-Location }
```

## Doğrulama

Paket denetimi yeni profilde v3 kaydının danışan ve sürüm kimliklerini yeniden okuyup parolalı yedekte v3 şemasını doğrular. Ayrıca `check_workspace_switch` beş ayrı paketli Python sürecinde v1 dosyasını hazırlar, v3'ü etkinleştirir, yeniden açıp boş öğünlü taslak kaydeder, tam v3 yedeğiyle v1'e döner ve iki dosyayı denetler. Aynı sınama geçici Windows kurulum işinde kurulan Python ile ayrı bir test profilinde çalıştırılır.

29 Aralık 2026 yerel denemesinde güncel Tauri yürütülebilir dosyası ve çalışma ortamı geçici dizine kopyalandı. Test kopyasına SQLite yol koruması eklendi. Gerçek WebView2 arayüzünde kurgusal ilk vaka kaydedildi, pencere kapatıldı ve ikinci süreçte kayıt yeniden açıldı. İki açılışta da bütünlük denetimi v3, bir danışan ve bir vaka sürümü gösterdi. Yerel denemede NSIS kurulumu veya kaldırma yapılmadı.

AGENTS.md içindeki korumalı pytest komutuna `prototypes/check_install.py` ekle. Git geçmişinde `31ca2d1917a31eecf16168edbae838056951498d` bulunmalıdır. Test yalnız o sürümün uygulama dizinini ve bağımlılık listesini geçici dizine çıkarır. Sürüm 0.8.0 ile yazılan v1 kaydının kimliğini, alanlarını ve SQLite dosyasının tüm baytlarını güncel ve eski kodla yeniden okuduktan sonra karşılaştırır.

Deneme derlemesi tamamlandığında korumalı pytest komutuna `prototypes/check_bundle.py` ekle. Test yürütülebilir dosyayı ve Python ortamını farklı bir konuma kopyalar. `--check-install` grafik ekran açmadan kurgusal özet isteği gönderir. Başarıda çıkış kodu 0, bağımlılık eksikse 1 beklenir. Ek kontrol paket içindeki Python yorumlayıcısıyla ayrı süreçlerde kurgusal kayıt oluşturur, yeniden listeler, günlük kopyayı kontrol eder ve parolalı yedekten ayrı dosyaya döner.

[Arayüz ve kayıt provası](../desktop/tests/packaged.mjs) aynı paket testinin parçasıdır. Node, Edge, desktop bağımlılıkları ve güncel arayüz derlemesi gerekir. Edge yalnız yerel derleme dosyalarını açar. Test, Tauri iletişim sınırında paket içindeki Python işlemini çağırır. Kurgusal kayıt, sayfa yenileme, kaydı yeniden açma, günlük kopya ve parolalı geri yükleme sınanır. Yerel Windows dosya seçicisinin elle kullanımı ve kurulu uygulamayı kapatıp açma ayrı kontrollerdir.

Kullanıcı önceki NutriCoreTrial 0.9.0 x64 kurulumunu tamamladığını ve uygulamanın açıldığını bildirdi. İlk başarılı [Windows iş akışında](https://github.com/dogcan/NutriCore/actions/runs/52407233355) eski Python kodundan yükseltme ve kaldırma denemesi geçti. Bu sonuç yeni Yedekler ekranının kurulu kopyasını kapsamaz. Paket imzasızdır. Bu deneme klinik sonuçları doğrulamaz.

## Platform bağımlılığı

29 Aralık 2026’da korumalı geçici Windows testinde sadece `app.database.protection` modülünün Windows veri koruma API’sini bulamadığı durum benzetildi. 1.207 testin 1.139'u geçti, 33'ü başarısız oldu ve 35'i hazırlıkta durdu. Etkilenen dosyalar danışanlar, danışan yolculuğu, şema geçişleri, masaüstü, takip, çalışma alanı ve günlük yedek testleriydi. Windows koruması açıkken aynı testlerin tamamı geçti. Bu deneme Linux çalıştırması değildir. Şifrelemesiz kayıt seçeneği veya test atlama eklenmedi.

Yerinde yükseltme öncesinde aynı Windows hesabında **Örnek vakayı aç** seçeneğini kullan. **Vaka etiketi** alanına `Deneme 01` yaz. **Kopya kaydet** ile kaydı onayla. Uygulamayı kapatıp yeniden aç ve kayıt listesinden aynı vakayı açabildiğini doğrula. Yükseltmeden önce uygulamayı kaldırma.
