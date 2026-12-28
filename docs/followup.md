# Danışan takibi

Bu bölüm kurgusal yetişkin eğitim vakaları içindir. Konsolda **Menü 46**, masaüstünde **Danışan takibi** aynı tarihli görüşmeleri okur. V2 ve v3 danışan dosyalarında çalışır. Yeni profil varsayılan olarak v1 kullanır. [Geçiş kılavuzu](client-migration.md) yedeğin doğrulanmasını ve yeni dosyanın ayrı hazırlanmasını anlatır. Uygulama dosyayı kendiliğinden dönüştürmez.

## İlk kayıt ve izlem

1. İlk görüşme için konsolda **1** ile tarih girip **37 → 7** ile kaydet. Masaüstünde **Yeni vaka** formundan ilk tarihi seçip **Kopya kaydet** düğmesini kullan. Tarih boşsa bugünün yerel tarihi alınır.
2. Kayıtlı vaka için **37 → 2** veya **Kayıtlar** bölümünü kullan. Etiket aynı olsa bile farklı kimlikler ayrı danışanlardır. Ayrı kopya oluşturmak eski danışanın takip geçmişini taşımaz.
3. Yeni görüşme için konsolda **46 → 1**, masaüstünde **Danışan takibi → Yeni görüşme** seç. Tarih son kayıttan sonra ve en geç bugün olmalı. Yaş ve boyu kontrol et. Ağırlığı yeniden gir. Sıvı durumunu seç. Çevre ölçümleri ve vücut kompozisyonu isteğe bağlıdır.
4. Kaydetmeden önce eski oturumdaki plan ve laboratuvar taslaklarını gözden geçir. Gerekenleri [v3 arşivine](client-workspace.md) kaydet. Onaylanan yeni görüşme boş bir çalışma alanı açar. Konsoldaki stres kaydı ve rapor tercihleri sıfırlanır. Kayıtlı planlar, laboratuvar sonuçları ve hedefler oluşturuldukları vaka sürümüne bağlı kalır.
5. Son görüşmenin ölçümlerini düzeltmek için masaüstünde **Son görüşmeyi düzelt** seç. Önceki girdilerle açılan formda boşaltılan ölçümler yeni sürümden çıkar. Konsolda **3–8** ile gerekli alanları değiştirip **37 → 8** ile kaydet. Aynı günün eski sürümleri korunur. Takip ekranında o günün son sürümü görünür.

Örneğin 1 Ocak'ta 95 kg, 1 Şubat'ta 91,5 kg kaydet. İkinci görüşmedeki yağ yüzdesini 25'ten 24'e düzelt. Geçmişte iki tarih ve üç vaka sürümü bulunur. İlk tarihte yağ yüzdesi ölçülmediyse grafikte yalnız ikinci tarihte bir nokta bulunur.

## Veri ve yorum sınırları

- Yeni görüşmeye etiket, cinsiyet ve anamnez metinleri aktarılır. Bu metinleri yeniden gözden geçir. Sıvı bilgisi, ölçüm uygunluğu ve kompozisyon karşılaştırma onayı yeniden değerlendirilir. Yeni ağırlık geçmişine önceki görüşmenin ağırlığı ve sıvı durumu eklenir. Yeni tarih aralıkları için kilo değişimi niyeti belirsiz başlar.
- Menü 5'te elle girilen geçmiş ağırlıklar birer görüşme oluşturmaz. Aynı güne iki ayrı görüşme eklenemez. Eski günlere aradan kayıt ekleme ve son görüşmeden daha eski görüşmeleri düzenleme desteklenmez.
- Masaüstünde **Grafikte göster** ile ağırlık, boy, BKİ, beş çevre ölçümü ve kompozisyon göstergelerinden birini seç. Tabloda değerlerin girildiği veya hesaplandığı belirtilir. Zaman ekseni takvim aralıklarını kullanır. Eksik değer çizgiyi keser. Gerçek sıfır korunur. Sıvı durumu değişince, kompozisyonda ayrıca yöntem, cihaz veya frekans değişince iki nokta birleştirilmez. Aynı etiket veya çizgi karşılaştırılabilirliği kanıtlamaz.
- Görüşme formu masaüstünde sekme değişiminde korunur. Kayıt çakışırsa form açık kalır. Danışan değişimi ve normal kapanış onay ister. Görüşme taslağı diske otomatik yazılmaz. Konsolda **!** ile iptal veya girdi hatası kalıcı kaydı değiştirmez. Yarım kalan konsol formu yeniden girilir.
- [Kişisel yedek](clients.md) için **37 → 3**, tüm geçmişi ayrı kimlikle yüklemek için **37 → 9** kullan. Aynı Windows profiline bağımlılık sürer.

## Kabul kapsamı

Tarih, danışan ve sürüm eşleşmesi, ölçüm tutarlılığı, kalıcı plan ve laboratuvar bağlantıları, yedekten dönüş, grafik boşlukları ve taslak iptali kurgusal örneklerle sınanır. Bu kontroller veri akışını doğrular. Bağımsız klinik doğrulama, uzun geçmişte performans, Windows profili kaybı ve gerçek kullanımda kullanılabilirlik değerlendirmesi açıktır. Grafik tanı veya tedavi önerisi üretmez.
