# NutriCore masaüstü

Windows'ta README'deki derleme adımlarını uygula. Python 3.13 ve bağımlılıkları proje kökündeki .venv içinde bulunmalı. GNU araç zincirinde MinGW-w64 ve windres gerekir. Bu bilgisayarda araçlar %LOCALAPPDATA%\NutriCoreDev altında bulunur. Yeniden derlemek için PowerShell oturumunda şu yolları tanımlayabilirsin.

```powershell
$t = Join-Path $env:LOCALAPPDATA 'NutriCoreDev'
$env:CARGO_HOME = "$t\cargo"
$env:RUSTUP_HOME = "$t\rustup"
$env:Path = "$t\node;$t\cargo\bin;$t\mingw64\bin;$env:Path"
```

Yerel derlemeden sonra proje kökünden desktop\src-tauri\target\debug\nutricore.exe açılır. EXE derleme anındaki proje konumuna bağlıdır. Proje taşınırsa yeniden derle. Kurulum paketi yoktur. Konsol main.py ile çalışır.

Örnek vaka bellekte açılır. Yeni vaka ile kurgusal bilgiler gir. BKİ ve yetişkin ağırlık aralığı mevcut CDC kurallarıyla hesaplanır. Görsel ölçek 10–45 arasında sınırlıdır. Ölçülen ağırlık ile referans aralığı karşılaştırılır. Klinik tanı üretilmez.

Kopya kaydet onay ister. Mevcut kopyayı değiştirmez. Kayıtlar ekranı yalnız açılabilir kopyaları listeler. Boy, yaş, cinsiyet veya ağırlık değişince eski kompozisyon temizlenir. Görüşme tarihi korunur. [Saklama koşulları](clients.md) geçerlidir.

Testler için proje kökünde AGENTS.md komutunu, desktop içinde npm test (Edge) ve src-tauri içinde cargo test --locked çalıştır. Tarayıcı testi Tauri yanıtlarını taklit eder. Rust testi kurgusal veriyi gerçek Python servisine gönderir ve veri tabanını açmaz.
