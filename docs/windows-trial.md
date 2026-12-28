# Windows deneme paketi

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

AGENTS.md içindeki korumalı pytest komutuna `prototypes/check_install.py` ekle. Git geçmişinde `31ca2d1917a31eecf16168edbae838056951498d` bulunmalıdır. Test yalnız o sürümün uygulama dizinini ve bağımlılık listesini geçici dizine çıkarır. Sürüm 0.8.0 ile yazılan v1 kaydının kimliğini, alanlarını ve SQLite dosyasının tüm baytlarını güncel ve eski kodla yeniden okuduktan sonra karşılaştırır.

Deneme derlemesi tamamlandığında korumalı pytest komutuna `prototypes/check_bundle.py` ekle. Test yürütülebilir dosyayı ve Python ortamını farklı bir konuma kopyalar. `--check-install` grafik ekran açmadan kurgusal özet isteği gönderir. Başarıda çıkış kodu 0, bağımlılık eksikse 1 beklenir.

Kullanıcı, NutriCoreTrial 0.9.0 x64 kurulumunu tamamladığını ve uygulamanın açıldığını bildirdi. Kurulu uygulamada hesaplama, kayıt kalıcılığı, yerinde yükseltme ve kaldırma ayrı kontrollerdir. Paket imzasızdır. Bu deneme klinik sonuçları doğrulamaz.

Yerinde yükseltme öncesinde aynı Windows hesabında **Örnek vakayı aç** seçeneğini kullan. **Vaka etiketi** alanına `Deneme 01` yaz. **Kopya kaydet** ile kaydı onayla. Uygulamayı kapatıp yeniden aç ve kayıt listesinden aynı vakayı açabildiğini doğrula. Yükseltmeden önce uygulamayı kaldırma.
