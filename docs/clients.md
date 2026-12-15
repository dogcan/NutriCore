# Kurgusal danışan kayıtları

Menü 37 yalnız Windows’ta kurgusal eğitim vakaları içindir. Kullanıcı verisi olarak gerçek kişi, iletişim bilgisi veya sağlık kaydı girme. Otomatik kayıt yoktur.

1. Aktif vakayı kaydetmek için **37 → 1** ile onay ver. Her seferinde yeni kopya oluşur. Görüşme tarihi, hasta modeli, anamnez, çevre ölçüleri, geçmiş ve kompozisyon Case modeliyle saklanır. Öğün, günlük plan, stres ayarları ve rapor tercihleri dahil değildir.
2. **37 → 2** ile kayıt aç. Aynı etiket oturumdaysa başka etiket gir. Vaka değişince ortak günlük planı kontrol et.
3. **37 → 3** ile seçtiğin kaydı yedekle. **37 → 4** ile yedeği oturuma aç. Özeti doğrula ve **37 → 1** ile yeni kayıt oluştur.
4. **37 → 5** kayıt, **37 → 6** yedek siler. İki işlem ayrı onay ister. Açık oturum ve diğer kopyalar korunur. Süreye bağlı silme ve güvenli fiziksel imha yoktur.

Dosyalar %LOCALAPPDATA%\NutriCore altında clients.sqlite3 ve case_backups klasöründedir. Yedek aynı disk üzerindedir. Disk kaybına karşı koruma sağlamaz. [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) kullanıcı kapsamında vaka içeriğini korur. Rastgele kayıt kimliği, kayıt sayısı ve dosya bilgileri görünür. Aynı Windows hesabını kullanan kişiler ayrıştırılmaz. Başka bir profilde kurtarma garanti edilmez. Bozuk veya açılamayan kopyalar atlanır. [Şema ve saklama planı](../ARCHITECTURE.md).
