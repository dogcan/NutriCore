# Danışan gelişim raporu ve PDF için veri akışı

28 Aralık 2026 · Masaüstü · v0.9.0

Önizleme başlığında ilk ve son görüşme tarihleri, v3 için son sürümleri gösterilen planların ve laboratuvar sonuçlarının sayısı yer alır. Bölüm düğmeleri yalnızca ekranda görünür. Yazdırma düzeni A4 ve 15 mm kenar boşluğu önerir. Yazıcı veya PDF ayarları sonucu değiştirebilir. Kaydetmeden önce sayfa geçişlerini ve uzun tablo satırlarını önizlemede kontrol et.

## Görüşme tarihi ve kayıt sürümü

Örneğin 1 Ocak görüşmesinde bir plan kaydedilip ağırlık aynı gün düzeltilirse grafikte düzeltilmiş ağırlık görünür. Plan ilk sürüme bağlı kalır. Planın uygulanacağı tarih ve laboratuvarın ölçüm tarihi de görüşme tarihinden farklı olabilir. Tarihe göre eşleştirme eski kaydı yanlış görüşmeye bağlayabilir.

## Kullanım

Kayıtlar bölümünde kurgusal danışanı aç. **Danışan takibi → Gelişim raporu** ile kayıtlı verileri incele. Taslaklar rapora girmez. Plan özeti enerji, makro besinler ve kayıtlı hedefleri kapsar. Hedefe göre sütunu, planın kayıtlı hedefleriyle karşılaştırmayı gösterir. Aralığın içinde fark sıfırdır. Dışında en yakın sınıra göre işaretli fark gösterilir. Pozitif tek değerli hedefte yüzde, planlanan toplamın hedefe oranıdır. Eksik veya kısmi veride fark ve yüzde hesaplanmaz. Kısmi değerler alt sınırdır. Çizgi eksik değeri gösterir.

**Yazdır / PDF kaydet** ile sistem yazdırma penceresini aç. PDF olarak kaydet seçeneğini veya Microsoft Print to PDF yazıcısını seç. Dosyayı proje dışında sakla. **Takibe dön** önizlemeyi kapatır. Yeni kayıtları görmek için raporu yeniden aç.

## [Python servisinin](../app/services/progress_report.py) okuma sırası

1. Masaüstünden seçilen danışanın kimliğini ve ekranda açık vaka sürümünü al. Kaydedilmemiş form alanlarını rapora katma. Aynı adlı danışanları kimlikle ayır.
2. [clients.database](../app/database/clients.py) üzerinden tek bir salt okunur SQLite işlemi içinde çalış. [history](../app/database/client_schema.py) danışana ait sürümleri sırayla doğrular. Son sürüm ekrandakiyle uyuşmazsa RevisionConflict ile dur. clients.versions sürüm kimliklerini sonuçtan çıkardığı için raporda history çiftlerini koru.
3. V1 için takip geçmişi desteklenmediğini bildir. V2 için yalnız görüşme ve ölçüm bölümlerini üret. V3 için aynı işlemde [read_all](../app/database/workspace.py) ile aynı danışanın arşivini oku. Her case_id değerini tam geçmişte ara. Bağlantı yoksa işlemi durdur. Boş arşiv ile desteklenmeyen şemayı ayrı göster. Şema değişikliği gerekmiyor.
4. [followup.visits ve measurement_row](../app/services/followup.py) ile ortak mantığı kullan. Yalnız grafik ve görüşme özeti için her günün son sürümünü seç. Son sürümün en güncel güne ait olduğunu doğrula. [Chart](../desktop/src/FollowUp.tsx) bileşenindeki tarih aralıklarını ve çizgi kesintilerini PDF görünümünde de koru. Eksik ölçümü sıfıra çevirme.
5. Önerilen plan özeti her plan serisinin son sürümünü, plan tarihini ve bağlı görüşme sürümünü gösterir. Aynı günün farklı serilerini koru. Tek öğünleri ve taslakları dışarıda bırak. Kayıtlı besin değerlerini ve varsa tarihsel hedefleri kullan. Güncel kataloğa başvurma.
6. Laboratuvar kayıtlarında özgün değer, birim, tarih, yöntem, örnek ve referans sınırlarını koru. [lab_list](../app/services/desktop_workspace.py) çıktısında case_id yer almadığından bağlantıyı arşiv kaydından taşı. Tanı veya tedavi yorumu ekleme.

## Windows doğrulaması · 28 Aralık 2026

Derlenmiş v0.9.0 uygulaması geçici bir Windows veri dizininde kurgusal v3 danışanıyla çalıştırıldı. **Yazdır / PDF kaydet** düğmesi WebView2 yazdırma önizlemesini açtı ve önizleme PDF'si oluştu.

Aynı rapor WebView2 üzerinden ayrıca A4 PDF olarak üretildi. 14 sayfanın metninde 26 görüşme, 26 plan ve 26 laboratuvar sonucu doğrulandı. Her sayfada görüşme için sıvı durumu ve boy, plan için sürüm ve toplam karbonhidrat, laboratuvar için test adı ve referans sayıları eşleşti. Türkçe başlık ve son laboratuvar kaydı okunabildi. Yazdırma ve geri dönüş düğmeleri çıktıda yer almadı.

Aynı kurgusal rapor Windows yazdırma önizlemesinde **PDF olarak kaydet** seçilerek **Farklı Kaydet** penceresinden kaydedildi. Varsayılan A4 ayarlarında 15 sayfa oluştu. Üst ve alt bilgilerde NutriCore, tauri.localhost ve sayfa numaraları göründü. Bunları istemiyorsan **Diğer ayarlar** altında üst ve alt bilgileri kapatıp önizlemeyi kontrol et.

Kaydedilen PDF'de 26 görüşme, 26 plan ve 26 laboratuvar sonucu bulundu. Sayfa başına aynı metin kontrolleri geçti. İki çıktı arasında sayfa sayısı değiştiği için tamlık kontrolünde kayıt sayılarını esas al. Bu deneme fiziksel baskıyı veya klinik doğrulamayı kapsamaz.

## Uzun geçmişte A4 çıktısı · 28 Aralık 2026

[Uzun geçmiş denemesinin](client-workspace.md) geri yüklenmiş veritabanıyla derlenmiş Windows uygulamasında aynı oturumda üç ölçüm yapıldı. Her denemede rapor yeniden açıldı. Önizleme süresi düğmeye tıklamadan son kaydın görünür olmasına, yazı tiplerinin yüklenmesine ve sayfa düzeninin hesaplanmasına kadar ölçüldü. PDF süresi WebView2 üzerinden Playwright ile doğrudan A4 belgesinin bellekte üretilmesini kapsar. Uygulamanın ilk açılışı, yazdırma penceresi ve diske yazma bu sürelere dahil değildir.

| İşlem | 1. deneme | 2. deneme | 3. deneme | Ortanca |
|---|---:|---:|---:|---:|
| Önizleme | 1392 ms | 1389 ms | 1388 ms | 1389 ms |
| PDF üretimi | 315 ms | 266 ms | 299 ms | 299 ms |

Üç PDF de 40 sayfa ve 325.021 bayttı. Metin çıkarımıyla görüşme sürümleri, 100 planın dokuzuncu sürümleri ve 100 laboratuvar sonucu sırasıyla doğrulandı. Sayfa başına plan ve kısmi değer sayıları, test ve referans sayıları eşleşti. Yazdırma düğmeleri PDF'ye girmedi. Test veritabanı bayt düzeyinde değişmedi. Bu yerel deneme farklı donanım veya yazıcı ayarları için süre garantisi vermez.
