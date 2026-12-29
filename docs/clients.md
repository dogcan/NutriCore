# Kurgusal danışan kayıtları

Menü 37 yalnız Windows’ta kurgusal eğitim vakaları içindir. Kullanıcı verisi olarak gerçek kişi, iletişim bilgisi veya sağlık kaydı girme. Vaka kaydı açık onay ister. V3 günlük plan taslağı ayrıca etkinleştirilebilir.

1. Aktif vakayı kaydetmek için **37 → 1** ile onay ver. Her seferinde yeni kopya oluşur. Görüşme tarihi, hasta modeli, anamnez, çevre ölçüleri, geçmiş ve kompozisyon Case modeliyle saklanır. Öğün, günlük plan, stres ayarları ve rapor tercihleri dahil değildir.
2. **37 → 2** ile kayıt aç. Aynı etiket oturumdaysa başka etiket gir. Aynı kayıt zaten açıksa oturumdaki düzenlemeler korunur. **37 → 7** ilk kayıtta oturum UUID’sini saklar. Aynı kimlikle ikinci kayıt reddedilir. **37 → 1** her zaman ayrı kimlik üretir.
3. **37 → 3** ile seçtiğin kaydı yedekle. **37 → 4** ile yedeği oturuma aç. Özeti doğrula ve **37 → 1** ile yeni kayıt oluştur.
4. **37 → 5** kayıt, **37 → 6** yedek siler. İki işlem ayrı onay ister. Açık oturum ve diğer kopyalar korunur. Süreye bağlı silme ve güvenli fiziksel imha yoktur.

[Danışan takibi](followup.md) için v2 veya v3 kaydı açıp Menü 46 ile görüşme tarihlerini incele.

## İsteğe bağlı danışan şeması v2

Yeni bir profilde ilk onaylı kayıt v3 dosyası oluşturur. Mevcut v1 ve v2 dosyaları kendiliğinden değişmez. [Çevrimdışı geçiş ve tam yedekleme kılavuzu](client-migration.md) ayrı dosya üzerinden geçişi anlatır.

- **37 → 8** açık v2 veya v3 danışanına yeni vaka sürümü ekler. Aynı kimlik korunur. Daha önce kaydedilen vaka sürümleri kalır. Vaka sürümü diyet revizyonu içermez.
- Başka bir oturum daha yeni sürüm kaydettiyse güncelleme reddedilir. Açık taslağı korumak için 37 → 1 ile ayrı kopya alabilirsin. Konsolda aynı kaydı seçmek açık taslağa döner. En güncel sürümü almak için kaydedilmemiş çalışmalarını koruduktan sonra yeni oturum aç.
- **37 → 3** v2 dosyasında seçilen danışanın tüm vaka sürümlerini tek şifreli yedeğe alır. **37 → 4** yalnız son sürümü oturuma getirir. **37 → 9** tüm geçmişi yeni danışan ve sürüm kimlikleriyle v2 dosyasına aktarır. Eski tek vakalık yedekler de bir sürüm olarak alınabilir.
- **37 → 5** v2 danışanını bütün vaka sürümleriyle birlikte siler. Mevcut yedekler ayrı kalır. İlk kayıt ve kopya oluşturma seçenekleri iki şemada da çalışır.

## İsteğe bağlı danışan şeması v3

[Menü 44, Menü 45 ve masaüstü](client-workspace.md) tarihli planları, sürümleri, taslakları ve ölçümleri aynı danışana bağlar. 37 → 3 bu kayıtları da yedekler. Tam geçmişi içeren v3 danışan yedeğini 37 → 9 ile yalnız v3 dosyasına aktarabilirsin. 37 → 5 danışanın tüm ilişkili kayıtlarını siler.

## Koruma ve sınırlamalar

Dosyalar %LOCALAPPDATA%\NutriCore altında clients.sqlite3 ve case_backups klasöründedir. Yedek aynı disk üzerindedir. Disk kaybına karşı koruma sağlamaz. [Windows DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) kullanıcı kapsamında vaka içeriğini korur. Rastgele kimlikler, sürüm sırası, kayıtlar arasındaki ilişkiler, kayıt sayısı ve dosya bilgileri görünür. Aynı Windows hesabını kullanan kişiler ayrıştırılmaz. Başka bir profilde kurtarma garanti edilmez. Bozuk veya açılamayan kopyalar atlanır. [Şema ve saklama planı](../ARCHITECTURE.md).
