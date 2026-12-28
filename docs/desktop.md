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

Düzenleme varsa vaka değiştirmeden önce onay istenir. İptal mevcut çalışmayı korur. Geçiş menü ve laboratuvar içeriklerini temizler. V3 plan arşivinde elle veya seçime bağlı otomatik [taslak kurtarma](client-workspace.md) bulunur. Kopya kaydet onay ister. İlk kayıt kimliği forma bağlanır. Mevcut kayıttan kopya üretmek aktif kimliği değiştirmez. Mevcut kopyayı değiştirmez. Kayıtlar ekranı yalnız açılabilir kopyaları listeler. Boy, yaş, cinsiyet veya ağırlık değişince eski kompozisyon temizlenir. Görüşme tarihi korunur. [Saklama koşulları](clients.md) geçerlidir.

[V2 danışan dosyasında](client-migration.md) bir kayıt açıp düzenlediğinde **Vakayı güncelle** aynı danışana yeni vaka sürümü ekler. Çakışma olursa form korunur. **Kopya kaydet** açtığın sürümden ayrı bir danışan oluşturur. Yeni kopyayla çalışmak için Kayıtlar listesinden o kopyayı aç. Kaydetme işlemleri menü ve laboratuvar taslaklarını içermez. Tam yedekleme ve geçiş için uygulama kapalıyken bakım komutlarını kullan.

## Danışan takibi

V2 veya v3 kaydı açınca [Danışan takibi](followup.md) bölümünde tarihli antropometri ve kompozisyon grafikleri görünür. Son görüşmeyi düzeltebilir veya daha yeni bir tarih için ölçüm girebilirsin. Açık görüşme formu kaydedilene veya iptal edilene kadar temel vaka alanları kilitlenir.

## Pencereyi kapatma

Kaydedilmemiş vaka, görüşme, plan veya laboratuvar girdisi varken Windows penceresini kapatmak onay ister. İptal, açık formu ve düzenlemeleri korur. Kaydetmeden çıkmayı onayladığında yalnız diske yazılmış kayıtlar korunur. Kaydetmek istiyorsan çıkışı iptal edip ilgili bölümün kayıt işlemini kullan. Otomatik plan taslağı açıksa da resmî plan sürümü oluşturulmamış değişiklikler için uyarı görebilirsin.

Kayıt sürerken pencere açık kalır. Sonucu kontrol edip yeniden kapat. Kapanış koruması yüklenemezse veri giriş ekranı açılmaz. Bu koruma normal pencere kapatma işlemini kapsar. İşlemi zorla sonlandırma, çökme veya elektrik kesintisinde onay gösterilemez.

## Testler

Testler için proje kökünde AGENTS.md komutunu, desktop içinde npm test (Edge) ve src-tauri içinde cargo test --locked çalıştır. Tarayıcı testi Tauri yanıtlarını taklit eder. Rust testi kurgusal veriyi gerçek Python servisine gönderir ve veri tabanını açmaz.
