# NutriCore ana planı · Hastalık profillerine göre otomatik menü oluşturma

30 Aralık 2026 · **Birinci ürün ve araştırma önceliği** · Tasarım aşaması

Amaç, diyetisyenin seçtiği ve doğruladığı profillere, kişisel hedeflere ve günlük yaşama uygun menü adaylarını sıfırdan oluşturmak. Diyetisyen her öğünün neden seçildiğini, hangi verilerin eksik olduğunu ve bir değişikliğin tüm güne etkisini görebilmeli. Bazen en yararlı sonuç, neden menü üretilemediğini açıkça göstermektir.

NutriCore eğitim ve karar desteği içindir. Yalnız kurgusal vakalar kullanılır. Sistem tanı koymaz, laboratuvar değerinden hastalık atamaz, ilaç veya tedavi düzenlemez. Bu belge klinik kural veya doğrulanmış ürün özelliği tanımlamaz.

## 1. Öncelik ve çalışma düzeni

- Geliştirme, bilimsel inceleme, katalog düzenleme ve test zamanının en büyük payını bu hedefe ayır. Dönem başında bir sonraki gösterilebilir çıktıyı, gerekli işleri ve ayrılan zamanı yaz. Dönem sonunda gerçekleşen süreyi aynı başlıklarla karşılaştır. Ölçülmemiş süreyi tahminle doldurma.
- Yeni bir iş önerildiğinde hangi menü senaryosunu iyileştirdiğini, hangi riski azalttığını ve sonucunu nasıl ölçeceğimizi kaydet. Bağımsız görsel yenilikler ve dağıtım genişletmeleri bu sıraya göre değerlendirilir.
- Veri kaybı, danışanların karışması, hatalı hesap veya yanıltıcı sonuç riski varsa önce o sorunu çöz. Bu çalışmalar ana hedefin kalite koşullarına dahildir.
- İlerlemeyi profil sayısıyla sınırlama. Tamamı izlenebilir kuralları, karşı örnekleri, çözülemeyen vakaları ve başarılı uçtan uca denemeleri birlikte raporla.

## 2. İlk gösterim nasıl çalışacak?

1. Diyetisyen kurgusal bir yetişkin vaka açar. Vaka sürümünü, değerlendirme tarihini ve seçtiği profilin kapsamını kontrol eder.
2. **Menü oluştur** ekranında bir gün, öğün saatleri, kullanılabilecek besin ve tarifler, porsiyon seçenekleri ve kişisel hedefleri belirler. Mevcut bir öğünü kilitleyebilir.
3. Ön kontrol, zorunlu alanları ve belirsiz kayıtları gösterir. Kullanıcı hangi kuralların bağlayıcı olduğunu ve hangi tercihlerin yalnız sıralamayı etkilediğini görür.
4. Sistem uygun adaylar varsa en fazla üç farklı günlük menü gösterir. Her biri için öğünler, net gramlar, doğrulanmış ev ölçüleri, günlük toplamlar, sınırlar ve eksikler görünür.
5. Diyetisyen bir alternatifi seçer, öğün kilitler veya besin değiştirir. Toplamlar ve etkilenen kurallar yeniden değerlendirilir. Önceki onay geçerliliğini kaybeder.
6. **Editöre uygula** açık taslağı tek işlemde değiştirir. Geri alma önceki menüyü geri getirir. Kalıcı plan kaydı ayrı bir kullanıcı işlemidir. Otomatik taslak açıksa etkisi uygulamadan önce açıklanır.
7. Aday yoksa sistem eksik girdiyi, çelişkiyi veya arama sınırını gösterir. Mevcut menü korunur.

İlk gösterimde yalnız bir günlük kurgusal örnek ve elle denetlenebilir küçük bir katalog kullanılır. Haftalık plan, alışveriş ve geniş profil listesi sonraki aşamalarda ele alınır.

## 3. Bugünkü altyapı ile hedef arasındaki fark

| Mevcut bileşen | Korunacak davranış | Gerekli geliştirme |
|---|---|---|
| [Gramaj motoru](../app/engine/optimization.py) | İzinli gramlar, sabit satırlar, eksik veri ve birim kontrolü | Öğün bileşenlerini seçmek, değiştirmek ve alternatif üretmek |
| [Gün hesabı](../app/engine/daily.py) ve [hedefler](../app/engine/targets.py) | Eksik katkı, gerçek sıfır, aralık ve işaretli fark | Her adayın nihai porsiyonlarla yeniden hesaplanması |
| [Profil incelemeleri](../app/clinical/plan_profiles.py), [diyabet](../app/clinical/diabetes.py), [böbrek](../app/clinical/kidney.py) | Kapsam, beyan ve açıklama ayrımı | Her kural için üretimde kullanılabilirlik incelemesi |
| [Katalog ve tarif çözümleme](../app/database/meal.py) | Kaynak, hazırlama biçimi, tarif sürümü ve porsiyon temeli | Bileşen, uygunluk, maliyet ve ev ölçüsü kanıtları |
| [Editör](../desktop/src/Editor.tsx) ve [arşiv](../desktop/src/PlanArchive.tsx) | Geçmiş, kayıtlı değerler, açık onay, danışan sınırı | Önizleme, sabitleme, değişiklik özeti ve yeniden kontrol |

[Mevcut optimizasyon](optimization.md) açık plandaki en fazla 25.000 gramaj kombinasyonunu tarar. Bu sınır yeni sistemin kapasitesi olarak kabul edilmez. Mevcut yöntem küçük örneklerde karşılaştırma için korunur. Profil değerlendirmesindeki her mesaj otomatik üretim kuralına çevrilmez.

## 4. Bilimsel kuralların hazırlanması

[Bilimsel standartlar](../SCIENTIFIC_STANDARDS.md) her profil için ayrı uygulanır. İlk teslim bir kural envanteri ve bağımsız örnek dosyasıdır. Bu aşamada klinik eşik eklenmez.

| Kural kartı alanı | Yazılacak bilgi |
|---|---|
| Kimlik | Sabit kimlik, sürüm, profil, sorumlu inceleyen, son kontrol tarihi |
| Kaynak | Kurum veya yazar, yayın ve sürüm, bölüm, sayfa veya tablo, URL veya DOI, düzeltmeler |
| Kapsam | Hedef nüfus, dışlamalar, birlikte bulunan durumlar, gerekli doğrulamalar |
| Girdi | Değer, birim, ölçüm tarihi, kaynak türü, zorunluluk, geçerlilik koşulu |
| Hesap | Denklem, birim dönüşümü, öğün veya gün kapsamı, alt ve üst sınırların dahil olma durumu |
| Karar | Bağlayıcı kısıt, uzman hedefi, tercih veya yalnız bilgi. Eksik veride izlenecek yol |
| Doğrulama | Elle çözülmüş örnek, eşitlik ve sınırın iki yanı, kapsam dışı vaka, beklenen açıklama |
| Durum | Taslak, kaynak incelemesinde, bağımsız kontrolde, eğitim senaryosuna açık veya askıda |

Kaynağın bir hedef sunması tek başına otomatik uygulama yetkisi vermez. Kişisel hedefin kim tarafından hangi vaka sürümü için seçildiği gösterilir. Bir kural değişince etkilenen örnekler ve kayıtlar listelenir. Önceki raporlar sessizce güncellenmez.

### Profil araştırma sırası önerisi

| Sıra | İnceleme alanı | İlk araştırma sorusu |
|---|---|---|
| 1 | Hipertansiyon | Mevcut sodyum hesabı, ek tuz beyanı ve kişisel sınır birlikte nasıl doğrulanır? |
| 2 | Tip 2 diyabet | Toplam ve kullanılabilir karbonhidrat nasıl ayrılır, öğün dağılımının kaynağı nasıl izlenir? |
| 3 | İki profilin birlikte seçilmesi | Aynı güne ve öğüne ait kurallar birbirini hangi durumda engeller? |
| 4 | Ağırlık yönetimi, dislipidemi ve kardiyovasküler profiller | Hedefin kaynağı ve katalogda eksik olabilen bileşenler nasıl gösterilir? |
| 5 | Böbrek profilleri | Hangi alt gruplar ayrıca incelenmeli, hangi bilgiler yokken değerlendirme durmalı? |
| 6 | Karaciğer, gastrointestinal profiller, çölyak, PKOS ve gut | Her başlık için hangi özgül veri, dışlama ve bağımsız inceleme gerekiyor? |

Bu sıra mühendislik önerisidir. İlk iki başlık mevcut hesapları küçük, denetlenebilir örneklerle sınamaya olanak verdiği için seçildi. Her satır bağımsız araştırma gerektirir. İki ayrı profilin kabul edilmesi birleşimlerinin otomatik olarak desteklendiği anlamına gelmez.

## 5. Girdiler ve veri kalitesi

- **Vaka** · Açık danışan ve vaka sürümü, tarih, uzman tarafından seçilen profiller, doğrulanan kapsam ve dışlamalar. Başka bir danışanın laboratuvarı, hedefi veya taslağı taşınmaz.
- **Hedef** · Besin ögesi kodu, birim, tek değer veya aralık, zaman kapsamı, kaynak, onay ve gerekçe. Kayıtlı hedef ile güncel hedef ayrılır. Sayısal hedef yoksa sistem kendiliğinden değer uydurmaz.
- **Gün düzeni** · Öğün adı, saat, sıra, zorunlu veya isteğe bağlı oluşu, kilitli satırlar, evde hazırlanabilirlik, saklama ve hazırlama süresi.
- **Kişisel seçimler** · Yapılandırılmış dışlamalar, alerji ve intolerans beyanları, kültürel tercihler, sevilmeyen besinler, bütçe ve erişim. Boş alanı açıkça verilmiş olumsuz yanıtla bir tutma.
- **Besin** · Katalog kimliği ve sürümü, kaynak, çiğ veya pişmiş biçim, yenebilir net miktar, ölçü dönüşümü, besin ögelerinin birimleri ve eksiklikleri.
- **Tarif** · Tüm bileşenler, tarif sürümü, pişmiş net verim, porsiyon temeli ve kullanılan kayıp varsayımları. İç içe tariflerde çözülemeyen bağlantıyı veya döngüyü bildir.
- **Fiyat** · Bölge, tarih, para birimi, paket ve yenebilir miktar. Fiyatı bilinmeyen ürünü ücretsiz sayma. Zorunlu bütçe sınırı doğrulanamıyorsa bunu açıkla.

Besin adından alerjen yokluğu çıkarılmaz. İçeriği veya gerekli çapraz temas bilgisi doğrulanamayan bir ürün ilgili dışlama için uygun işaretlenmez. Serbest metni tek başına güvenlik kontrolü olarak kullanma. Belirsizlik ilgili adayla sınırlıysa adayı ele ve nedenini say. Tüm planı etkiliyorsa üretimi durdur.

## 6. Kural birleştirme ve durma kararları

1. Kapsamı ve zorunlu girdileri doğrula. Desteklenmeyen profil veya birleşim varsa hangi incelemenin eksik olduğunu bildir.
2. Aynı besin ögesi, ölçüm temeli, zaman dilimi ve birimdeki bağlayıcı aralıkları bir araya getir. Alt sınırların en büyüğü ve üst sınırların en küçüğü ile kesişimi bul. Açık ve kapalı sınırları koru.
3. Farklı zaman dilimlerini ayrı değerlendir. Bir öğün sınırını gün geneline yayma. Kaynakla doğrulanmamış dönüşüm yapma.
4. Kilitli öğünlerin katkısını baştan hesapla. Kilit bir kısıtı bozuyorsa satırı ve kuralı göster. Kullanıcının kilidini veya kuralı kendiliğinden kaldırma.
5. Kalan adayları bağlayıcı kısıtlardan geçir. Tercihler yalnız geçen adayları sıralar. Daha düşük maliyet veya daha yüksek çeşitlilik bir ihlali telafi edemez.

**Klinik anlam taşımayan sınama örneği** · A kuralı X için 4–8, B kuralı 6–9 istiyorsa ortak kapalı aralık 6–8 olur. B alt sınırı 9 yapılırsa iki kaynak birlikte gösterilir ve üretim durur. B alt sınırı 8 ise yalnız 8 kalır. Açık sınırda bu sonucun değiştiği ayrıca sınanır.

| Sonuç | Ekrandaki açıklama ve sonraki işlem |
|---|---|
| Eksik bilgi | Alanı, kaynağını ve etkilenen kuralı göster. Girdiye dön. |
| Kural çelişkisi | Çatışan sınırları ve kökenlerini yan yana göster. Uzman değerlendirmesi iste. |
| Aday havuzu yetersiz | Hangi öğünde kaç adayın hangi nedenle elendiğini göster. Kataloğu veya izinli seçenekleri incele. |
| Uygun çözüm bulunmadığı kanıtlandı | Taranan sonlu alanı veya çözücünün kanıtını belirt. Sonucu bu kapsamla sınırla. |
| Süre veya kaynak sınırı | Aramanın tamamlanmadığını bildir. Uygunsuzluk ya da en iyi çözüm iddiasında bulunma. |
| Doğrulama başarısız | Uygulamayı engelle, açık taslağı koru ve kişisel veri içermeyen hata kodu üret. |
| Doğrulanmış aday | Sağlanan kısıtları, bilinmeyenleri ve sınırlamaları göster. Kullanıcı seçimini bekle. |

## 7. Menü kurma ve arama yöntemi

**Aday hazırlığı.** Önce öğünün yapısını tanımla. Örneğin kahvaltı ve akşam için farklı yemek bileşenleri, Türk mutfağına ait tarifler ve kullanıcı tarafından onaylanmış eşleşmeler olabilir. Her bileşen için kabul edilebilir besinler, ev ölçüleri, minimum ve maksimum porsiyonlar ile adımlar açıkça listelenir. Katalogda bulunmayan ölçü türetilmez.

**Küçük örnek.** Üç öğün, her öğünde iki alternatif ve her alternatifte iki porsiyonla 64 olasılık oluştur. Bir satırın sabit olduğu ve bir bileşenin eksik olduğu sürümleri ekle. Elle oluşturulmuş aday listesiyle tam taramayı karşılaştır. İlk çözümde dış bağımlılık gerektirmeyen yöntemi dene.

**Sıralama.** Uygun adaylarda önce uzmanın önem sırasına göre hedef aralığına uzaklığı, ardından tercihler, maliyet, hazırlama süresi ve tekrarı değerlendir. Birimleri doğrudan toplama. Her bileşenin ölçeğini, ağırlığını ve eksik veri davranışını kaydet. Sıfır hedefe bölme. Eşitlikte kararlı bir kimlik sırası kullan. Sıralama değerini klinik uygunluk puanı olarak sunma.

**Çeşitlilik.** Yalnız gram değişen aynı yemek dizisini farklı alternatif sayma. Öğünlerdeki farklı ana bileşenleri ve tarifleri göster. Üç farklı menü yoksa bulunan sayıyı ve nedeni bildir.

**Büyütme kararı.** Tam tarama, erken eleme ve gerekirse karma tamsayılı doğrusal programlamayı aynı örneklerde karşılaştır. Sonuç doğruluğu, süre, bellek, açıklanabilirlik, lisans, Windows paketi ve çevrimdışı kullanım ölçülmeden çözücü seçme. Süre aşımı ve iptali ayrı test et.

**Son kontrol.** Seçilen net gramlarla normal günlük hesap yolunu tekrar çalıştır. Toplamları, birimleri, kilitleri, dışlamaları ve tüm bağlayıcı kuralları yeniden denetle. Ev ölçüsüne çevirmek miktarı değiştiriyorsa yeniden hesapla. Ekran yuvarlamasını karar girdisi yapma. Arama ile kontrol çelişirse adayı uygulama.

## 8. Teknik sınırlar ve kayıt güvenliği

| Katman | Sorumluluk |
|---|---|
| Python klinik modülleri | Kapsam, kaynak, gerekli alanlar ve uzman onaylı kurallar |
| Python hesap motoru | Veritabanından ve arayüzden bağımsız aday üretimi, karşılaştırma, denetim ve gerekçeler |
| Uygulama servisleri | Katalog çözümleme, vaka sürümü, istek doğrulama, iptal, önizleme ve uygulama denetimi |
| SQLite ve yerel koruma | Yetkili kaydı okuma, kaynak sürümleri, mevcut yedek ve arşiv davranışları |
| React ve Tauri | Girdiler, uyarılar, alternatif seçimi, fark görünümü, kilitler ve geri alma |

Önizleme girdileri ile sonuçları eşleştir. Vaka, profil, hedef, katalog, tarif, kural sürümü, kilit veya porsiyon değişince eski sonucu uygulamayı reddet. Geç dönen önceki isteği ekrana taşıma. Kullanıcı arayüzünden gelen toplamları güvenilir kabul etme.

İlk denemede önizleme bellekte tutulur. Kalıcı kayıt gerekirse önce hangi alanların mevcut arşivde korunabildiğini incele. Yeni alanlar için [şema geçiş planı](../ARCHITECTURE.md#şema-geçişi), eski kaydı okuma, yedekleme, geri dönüş ve farklı sürümlerle uyumluluk örnekleri hazırlanır. Gerçek kayıtlar test girdisi yapılmaz.

## 9. Haftalık plan ve günlük kullanım

- Günlük senaryolar kabul edildikten sonra yedi günlük çizelgeye geç. Günlük bağlayıcı sınırları her gün denetle. Haftalık ortalama bir günlük ihlali gizleyemez.
- Önceki günlerin ana yemeklerini, kullanıcının tekrar iznini, hazırlanma süresini ve sabit günleri dikkate al. Tek günü yenilerken kilitli günleri koru ve haftanın tamamını yeniden kontrol et.
- Alışverişte tarifleri bileşenlerine ayır. Yenebilir miktar, çiğ satın alma miktarı ve paket adedini ayrı göster. Kaynağı olmayan dönüşümü boş bırak.
- Ekranda ve PDF'de plan sürümü, tarih, ölçüler, doğrulanamayan alanlar ve eğitim kapsamı görünür olmalı. Türkçe karakterleri, uzun tarifleri, sayfa geçişlerini ve yazdırma önizlemesini sına.

## 10. Aşamalar ve ilerleme koşulları

| Aşama | Teslim | Sonraki aşamaya geçiş kanıtı |
|---|---|---|
| A0 · İlk iş | Kural envanteri, kapsam tablosu, kurgusal örnekler | Her kuralın kaynağı veya açık eksikliği ve beklenen durma nedeni kayıtlı |
| A1 | Hastalıktan bağımsız kural birleştirme | Eşitlik, açık sınır, birim, eksik veri ve çelişki örnekleri geçiyor |
| A2 | Küçük katalog, tarifler ve ölçüler | Her adayın kaynağı izleniyor, bilinmeyen bileşenler ayrılıyor |
| A3 | Tek günlük üretim ve ayrı denetim | 64 olasılık referansla eşleşiyor, geçersiz aday sunulmuyor |
| A4 | İlk tek profil ve editör önizlemesi | Kaynak ve bağımsız örnek incelemesi tamam, onaysız değişiklik yok |
| A5 | İkinci profil ve doğrulanmış birleşim | Her iki profil ayrı ve birlikte sınandı, çatışmada üretim duruyor |
| A6 | Alternatifler, kilitleme ve değişim | En fazla üç farklı aday, yenileme ve tek adımda geri alma çalışıyor |
| A7 | Haftalık plan ve alışveriş | Günlük kurallar, tekrarlar, miktar dönüşümleri ve kısmi yenileme doğrulandı |
| A8 | Paket ve bağımsız inceleme | Kurulu Windows denemesi, geri yükleme, performans ve bilimsel inceleme raporları mevcut |

Aşamalar sürüm numarası değildir. Yeni profil eklenirken ilgili A0–A5 kontrolleri o profil ve desteklenen her birleşim için tekrarlanır.

### 30 Aralık 2026 · İlk teknik deneme

- **A0** · [Sodyum envanteri ve bağımsız örnekler](menu-sodium.md) hazırlandı. Dış inceleme ve kişisel hedef kaynağının doğrulanması açık. Hastalık profili etkinleştirilmedi.
- **A1** · [Kural kesişimi](../app/engine/menu_search.py) aynı öge ve zaman kapsamındaki açık ve kapalı sınırları birleştirir. Gün ve öğün ayrı denetlenir. Farklı birimler reddedilir. Verilen sınırlar dışında varsayılan hedef yoktur.
- **A2** · [Katalog incelemesi](../app/engine/menu_catalog.py) tek düzeyli tarifleri ve besinleri kimlik ve kaynak çiftine göre kontrol eder. İzinli, dışlanmış ve bilinmeyen girdiler ayrılır. Kullanıcı beyanı toplama, iç içe tarifler, alerjen kanıtı ve çapraz temas doğrulaması açık.
- **A3** · [Kurgusal referans testi](../tests/test_menu_search.py) 64 birleşimin yedisini doğruladı. Her aday normal gün hesabından geçer. Birleştirilen sınırları geçen adaylar özgün karşılaştırmalarla tekrar kontrol edilir. Kontroller aynı toplamı kullanır. Ayrı bir klinik doğrulama yapılmadı.

Denemede önce katalog incelemesine izin ve dışlama listeleri verilir. Dönen öğün seçenekleri ile kurallar arama motoruna iletilir. Boş kalan öğün atlanmaz. Arama en fazla 25.000 birleşimi tam tarar. Eksik veri ve kural ihlali ayrı sayılır. Tek bir aday birden fazla kuralı ihlal edebilir. Bu nedenle kural başına sayılar toplanarak elenen aday sayısı bulunmaz.

İlk deneme yalnız Python içinde çalışır. Masaüstüne, kalıcı kayda ve hastalık profillerine bağlanmadı. Ayrılan ve gerçekleşen çalışma süresi ayrı ölçülmedi.

### 30 Aralık 2026 · Önizleme ve bağımsız hesap denetimi

[Önizleme servisi](../app/services/menu_preview.py) küçük kurgusal katalogda her adayın zorunlu ögelerini kaynak değerlerinden kesirlerle yeniden hesaplar. Gram girişinde miktar temel grama, porsiyon girişinde porsiyon sayısına bölünür. Her özgün kural kendi öğününde veya gün genelinde denetlenir. Bir aday ilk taramadan geçer ama ikinci kontrolde kalırsa önizleme durur. İlk taramanın elediği adaylar tekrar aranmaz.

Sıralama yalnız çağıranın verdiği günlük hedeflerle çalışır. Her hedef için aralığa mutlak uzaklık kendi biriminde hesaplanır. Önce ilk hedef, eşitlikte sıradaki hedef değerlendirilir. Eksik değer o hedefte bilinen değerlerden sonra gelir. Sıfır hedefte bölme yapılmaz. Hedeflerin sırası sonucu etkiler, varsayılan bir klinik önem sırası yoktur.

Her öğünde besin ve tarif kimlikleri karşılaştırılır. Satır sırası ve gramaj değişikliği ayrı alternatif oluşturmaz. Aynı içerikte en yakın seçenek, tam eşitlikte ilk verilen porsiyon korunur. Farklı içeriklerin eşitliğinde kimlik sırası kullanılır. En fazla üç alternatif ve toplam farklı menü sayısı döner.

Canlı katalog denemesinde `preview_catalog` ve `confirm_catalog` kullanılır. Her okumada SQLite salt okunur açılır. Tek okuma işlemi içinde tüm seçenekler kaynaktan çözülür. Seçilmeyen tarifin sürümü değişirse bile eski önizleme geçersizdir. Onay anında çağıran güncel vaka, katalog, kurallar ve hedeflerle yeni bir istek sağlamalıdır. Servis önceki istekle eşleşmeyi denetler ve sonuçları yeniden üretir. Yalnız bellekteki öğünler döner. Onaydan sonra ayrı bir kalıcı yazma işlemi eklenirse o işlemde de sürümler yeniden doğrulanmalıdır.

[Otomatik testler](../tests/test_menu_preview.py) yuvarlama kaynaklı yanlış kabulü, kaynak değişimini, onay ve danışan ayrımını, sıfır hedefi ve çeşitlilik sırasını kapsar. Kontrol aynı katalog verilerini kullandığı için kaynağın bilimsel doğruluğunu kanıtlamaz.

### 30 Aralık 2026 · İlk tek profil denemesi

[S8 örneği](menu-sodium.md) hipertansiyon eğitim profilinin kapsam kontrolünü, tarihli kurgusal sınırı ve plan dışı tuz beyanını günlük aramaya bağlar. Eksik katkı, sınır ihlali ve uygun sayılan birleşimler ayrı raporlanır. Bu bir A4 hazırlık çalışmasıdır. Gerçek profil etkinleştirme, bağımsız bilimsel inceleme ve editör bütünleştirmesi açık kalır.

### 30 Aralık 2026 · S9 günlük hedef denemesi

Proje kökünde PowerShell ile `.\.venv\Scripts\python.exe -X utf8 -B -m prototypes.daily_menu` çalıştır. [Kurgusal örnek](../prototypes/daily_menu.py) S8'in üç öğününü ve dış tuz beyanını kullanır. Enerji katalogdan ayrı bir değer olarak alınır. Toplam karbonhidrat yerine kullanılabilir karbonhidrat konmaz. Örnek hedefler yalnız test girdisidir. Tıbbi öneri veya hastalıktan türetilmiş hedef içermez.

[Günlük menü servisi](../app/services/menu_daily.py) enerji (kcal), protein, toplam karbonhidrat ve yağ (g) için dört açık hedef ister. Bu ögelerden birinin toplamı eksikse ilgili aday elenir. Sodyum sınırı ve önceden verilen öğün kuralları korunur. Ek olarak bağlayıcı seçilen hedeflerin iki sınırı da dahil edilir. Tek nokta bağlayıcı seçilirse tam eşitlik gerekir. Diğer hedeflerden sapmalar menüleri öncelik sırasına göre sıralar. Uzaklıklar farklı birimler arasında toplanmaz.

İlk denemede enerji 1750, protein 80–90, toplam karbonhidrat 220–225 ve yağ 55–60 sırasıyla değerlendirilir. İkinci denemede protein aralığı da bağlayıcıdır.

| Kodlar | Enerji (kcal) | Protein (g) | Toplam KH (g) | Yağ (g) | Dış katkı dahil sodyum (mg) | Protein bağlayıcıysa |
|---|---:|---:|---:|---:|---:|---|
| A/D/E | 1750 | 90 | 225 | 54 | 1800 | Kalır |
| B/C/E | 1750 | 75 | 230 | 58 | 1800 | Elenir |
| A/C/E | 1700 | 80 | 220 | 55 | 1600 | Kalır |
| A/C/F | 1800 | 75 | 230 | 64 | 1800 | Elenir |

İlk üç sıra gösterilir. Dört hedefin tamamı bağlayıcı seçilirse bu katalogda sonuç yoktur. Servis sınırları gevşetmez. [Testler](../tests/test_menu_daily.py) 24 öncelik sırası ve 16 bağlayıcılık seçiminin 384 birleşimini tablodaki bağımsız beklentilerle karşılaştırır. Bu aşama yalnız bellekte çalışır. Gerçek besin içeriği, klinik yeterlilik ve masaüstü uygulaması bu örneğin kapsamı dışındadır.

### 30 Aralık 2026 · S10 katalogdan öğün oluşturma

Proje kökünde PowerShell ile `.\.venv\Scripts\python.exe -X utf8 -B -m prototypes.catalog_menu` çalıştır. [Örnek](../prototypes/catalog_menu.py) depodaki USDA SR Legacy 2018-04 arşivini doğrular ve geçici bir SQLite kataloğuna aktarır. Porsiyon kayıtlarını ve mevcut mercimek çorbası ders tarifini yükler. Kullanıcı kataloğuna bağlanmaz.

[Öğün oluşturucu](../app/services/menu_builder.py) her öğün için tanımlanmış bileşenlerin her birinden bir seçenek seçer. Besinler FDC kimliği, tarifler kimlik ve sürüm ile okunur. İzinli gramlar, ilgili besine kayıtlı ölçünün katları veya tarif porsiyonları kullanılır. Örneğin USDA 91108 kodlu ekmek dilimi 32 g, 92500 kodlu büyük haşlanmış yumurta 50 g gelir. Çorba tarifi 1650 g ve altı porsiyondur. Pişirme kaybı katsayısı uygulanmaz. Hazırlama biçimiyle birlikte özgün katalog bilgileri bellekte korunur.

| Öğün | Bileşenler | Birleşim |
|---|---|---:|
| Kahvaltı | Yumurta, tam buğday ekmeği, domates veya salatalık, ceviz | 16 |
| Öğle | Mercimek çorbası, bulgur, yoğurt | 8 |
| Akşam | Nohut, tavuk veya alabalıktan biri, bulgur, elma ve zeytinyağı | 24 |

16 × 8 × 24 = 3072 birleşim denenir. S9'un kurgusal hedefleriyle bu örnekte altı farklı içerik kalır ve üçü gösterilir. Yalnız sodyum sınırı bağlayıcıdır. Enerji hedefine yaklaşmak makro hedeflerinin sağlandığı anlamına gelmez. Ekranda her ögenin durumu ayrı gösterilir. Öğün bileşenleri örneğe özel seçilmiştir. Türkçe etiketler yerel açıklamadır. Katalog değerlerinin Türkiye'deki belirli bir ürünle eşleştiği veya alerjen doğrulaması yapıldığı varsayılmaz.

[Testler](../tests/test_menu_builder.py) ilk üç adayda tarif malzemelerini SQLite tablolarından bağımsız okuyup kesirlerle beş günlük toplamı denetler. Kaynak değişikliği, eksik ölçü, dışlanan tarif bileşeni, geçersiz miktar ve arama sınırı ayrıca sınanır. Katalog oluşturma yalnız geçici hazırlık aşamasında yazma yapar. Aday üretimi tek bir salt okunur işlem kullanır. Henüz masaüstü bağlantısı yoktur.

### 30 Aralık 2026 · S11 tarifler ve bağlayıcı hedefler

Proje kökünde PowerShell ile `.\.venv\Scripts\python.exe -X utf8 -B -m prototypes.turkish_menu` çalıştır. [Yeni örnek](../prototypes/turkish_menu.py) S10 kahvaltısını korur. Öğle yemeğinde mercimek çorbası, pirinç veya patates ve cacık bulunur. Akşam tavuk veya alabalığa fasulye piyazı ya da mercimek salatası ve bir meyve eşlik eder. Yeni tarifler ders amacıyla tanımlandı. Salatalarda pişmiş bakliyat kayıtları kullanıldı. Tariflerin net miktarı girdi toplamıdır. Klinik uygunluk ve gerçek mutfak verimi değerlendirilmedi.

S9 hedefleri değiştirilmedi. Öğün ve porsiyon seçenekleri bu hedeflere uyan örnekler aranarak seçildi. Sonuçlar farklı hedeflere veya kişilere genellenemez. İlk araştırmada daha geniş seçenekler ayrı bir hesapla incelendi. Aşağıdaki sayılar yalnız sabitlenmiş 16 × 12 × 96 seçenek içindir.

| Bağlayıcı koşullar | Taranan | Geçen | Farklı içerik | Gösterilen |
|---|---:|---:|---:|---:|
| Dış katkı dahil sodyum, protein, toplam karbonhidrat ve yağ | 18.432 | 164 | 20 | 3 |
| Aynı koşullar ve tam 1750 kcal | 18.432 | 2 | 1 | 1 |

İkinci satırda pirinç ve elma gramları farklı iki birleşim aynı içeriği temsil eder. Eşitlik ekran yuvarlamasından önce sınanır. [Bağımsız kontrol](../tests/test_menu_builder.py) tarif malzemelerini ve öge miktarlarını ham SQL satırlarından okuyup bütün günleri kesirlerle yeniden sayar. Katalog verisinin kendisini doğrulamaz.

**Yerel hız ölçümü.** S10 için aynı 3072 birleşimde üçer çalışmanın ortancası 4,460 saniyeden 0,514 saniyeye düştü. Katalog hazırlığı ve ekran çizimi hariç, seçeneklerin okunması ve önizleme dahil edildi. Her öğün seçeneğinin günlük hesapta kullanılan değerleri ile bağımsız kesir katkıları ayrı ayrı, yalnız tek arama boyunca saklanır. Her birleşimde günlük toplama ve kural denetimi devam eder. Süre otomatik kabul eşiği değildir.

### 30 Aralık 2026 · S12 geniş katalog ve erken eleme

Proje kökünde `.\.venv\Scripts\python.exe -X utf8 -B -m prototypes.wide_menu` ile [geniş arama denemesini](../prototypes/wide_menu.py) çalıştır. S11'e pişmiş esmer pirinç, arpa, hindi, somon, armut ve şeftali seçenekleri eklenir. Kurgusal örneklerde sodyumun yanı sıra dört hedef de bağlayıcıdır. Aralık uçları dahildir. Sayılar yalnız test girdileridir.

| Enerji (kcal) | Protein (g) | Toplam KH (g) | Yağ (g) | Geçen birleşim | Farklı içerik |
|---|---|---|---|---:|---:|
| 1750 | 80–90 | 220–225 | 55–60 | 2 | 1 |
| 1550–1600 | 75–85 | 185–205 | 45–55 | 4872 | 229 |
| 1850–1900 | 90–100 | 225–245 | 60–70 | 307 | 96 |
| 2200–2250 | 100–110 | 260–280 | 65–75 | 0 | 0 |

Her satırda 16 × 32 × 384 = 196.608 birleşim değerlendirildi. Son satırda yalnız bu katalog ve porsiyon kümesi içinde sonuç bulunmadı. Dört satırın her birinde aynı girdilerle `search(..., wide=True, indexed=False)` çalıştırıldı. Tam aday listeleri, sıraları, eksik veri ve ihlal sayaçları hızlandırılmış sonuçla eşleşti. Bu karşılaştırma arama yöntemini sınar. İki yöntem aynı katalog değerlerini kullanır.

**Yöntem.** [Arama motoru](../app/engine/menu_search.py) son öğünün seçeneklerini öge bazında sıralar. Önceki öğünlerin her birleşimi için açık veya kapalı sınıra uyan son öğünleri ikili aramayla bulur. Bütün kuralların izin verdiği seçenekleri özgün sırada günlük hesapla yeniden denetler. Birleşim sayısı erken elenenleri de içerir. Bir aday birden fazla kuralı ihlal edebilir. Eksik zorunlu değer, uyumsuz tanım, öğün düzeyinde kural veya son öğünde 2–512 dışında seçenek sayısı varsa tam tarama kullanılır.

**Sınırlar.** Varsayılan 25.000 birleşim korunur. Yalnız açıkça `wide=True` seçilen araştırma çalışmasında üst sınır 250.000 olur. Öğün oluşturucuda tek öğün için 25.000 seçenek, aramada en fazla 25.000 eşleşme tutulur. Sınır aşılırsa kısmi liste döndürülmez.

**Yerel ölçüm.** S11'de üç makro ve sodyum bağlayıcıyken, aynı hazırlanmış 18.432 birleşimde üçer önizlemenin ortancası 1,803 saniyeden 0,077 saniyeye düştü. Katalog kurulumu ve arayüz bu süreye dahil değildir. Bu hız farkı diğer veri kümeleri için garanti değildir.

### 30 Aralık 2026 · S13 ara öğün ve haftalık tekrar denemesi

PowerShell ile proje kökünde `.\.venv\Scripts\python.exe -X utf8 -B -m prototypes.weekly_menu` çalıştır. [Örnek](../prototypes/weekly_menu.py) yalnız geçici dizinde [USDA arşivini](distribution.md#lisans) kullanır. S12'nin son kurgusal hedef kümesi korunur. Ara öğünde süt veya yoğurt, muz veya kuru kayısı ve iki yulaf miktarı denenir. Akşam seçenekleri de değiştirilmiştir. Sonuç farkı yalnız ara öğüne bağlanamaz.

Ön denemede 196.608 birleşimden 150 tanesi beş sınırı birlikte karşıladı. Gramajları tek içerik sayınca 44 farklı menü kaldı. Haftalık aşama ayrı çalışır. Örnek, her gün için süt ürünü ve meyve çiftini önceden belirler. İki yulaf miktarı ile 49.152 günlük birleşim kalır. Tarihli kurgusal onaylar yalnız bu denemeye aittir.

[Haftalık servis](../app/services/menu_week.py) aynı danışan ve sürümler için ardışık yedi günü kontrol eder. Her günün sınırları bağımsız uygulanır. Günlük önizlemelerin ilk üçer adayından en fazla 2187 hafta denenir. Aynı günlük içerik tekrar edemez. Akşamın ilk satırındaki ana yemek ardışık günlerde aynı olamaz. Kalan haftalar önce art arda aynı ara öğünü azaltacak, sonra akşam ana yemeklerini dengeli dağıtacak şekilde sıralanır. Kahvaltı veya öğle öğünleri tekrarlanabilir.

Bir günde aday yoksa tarih bildirilir. Tekrar koşulları sağlanamıyorsa yalnız incelenen kısa listeler için sonuç bulunamadığı belirtilir. Bu yöntem olası bütün haftaları taramaz. [Testler](../tests/test_menu_week.py) kaynak kaydını, günlük sınırları, farklı gramajla tekrarı, tarihleri ve vaka ayrımını denetler. Kalıcı kayıt, masaüstü, alışveriş listesi ve bağımsız klinik inceleme açık kalır.

### 30 Aralık 2026 · S14–S16 haftalık deneme

Proje kökünde PowerShell ile [örneği](../prototypes/weekly_shopping.py) çalıştır. S13'teki dört öğünlü kurgusal vakayı ve geçici kataloğu kullanır. Menü, alışveriş listesi ve onaylar bellekte kalır.

```powershell
.\.venv\Scripts\python.exe -X utf8 -B -m prototypes.weekly_shopping --gun 7 --izle 173468
```

| Seçenek | Sonuç |
|---|---|
| `--gun 0` | S13 haftasını korur ve alışveriş listesini gösterir. |
| `--gun 1` … `--gun 7` | Sırayla 30 Aralık 2026 ile 5 Ocak 2027 arasındaki bir günü yeniler. Varsayılan 7. Değişen öğünlerin iki halini gösterir. |
| `--izle 173468` | Sofra tuzunun gün, öğün, satır, tarif kimliği ve sürümüne göre katkılarını kesirle gösterir. Diğer malzemeler için tablodan FDC kimliği seçilebilir. |
| `--sure 30` | Geçici katalog hazırlandıktan sonra bütün işlemler için toplam 30 saniye tanır. Süre verilmezse mevcut arama boyutu sınırları geçerlidir. |

**S14 · Tek gün yenileme.** [Haftalık servis](../app/services/menu_week.py) eski seçimleri kullanmadan önce güncel girdilerle yedi günlük önizlemeyi yeniden üretir. Tarih, vaka, beyan, tarif içeriği, kurallar, sonuç veya sürüm değişmişse yeni önizleme gerekir. Çağıran güncel girdileri sağlamalıdır. Servis kullanıcı kataloğunu kendiliğinden okumaz. Altı günün satırları ve gramajları sabit kalır. Seçilen günün en fazla üç adayından aynı içerik çıkarılır. Kalanlar haftalık tekrar koşullarından geçirilir. Kısa liste tükenirse ilk hafta korunur.

**S15 · Malzemeler.** [Hesap motoru](../app/engine/menu_shopping.py) aynı FDC kimliği ve kaynak bilgisine sahip katkıları toplar. Tarifin her malzemesi için net girdi gramını, seçilen porsiyon sayısı / tarifin porsiyon sayısı ile çarpar. Gramla seçilen tarifte çarpan, seçilen gram / bitmiş tarif gramıdır. Tarif verimi ikinci kez uygulanmaz. Doğrudan eklenen besinlerle tarif katkıları birlikte sayılır. Plan dışı tuz beyanı günlük sodyum hesabında kalır.

Katalogdaki hazırlama biçimi korunur. Örneğin 3610 g pişmiş pirincin çiğ karşılığı bilinmiyor. Dönüşüm verilen satırda alım gramı = toplam net gram × örnek çiğ gram / örnek net gram. Paket gramı da verilmişse hafta toplamı bu değere bölünür ve yukarı yuvarlanır. Hesapta Python `Fraction` kullanılır. Tabloda iki ondalık gösterilir. Yalnız yulaf için kurgusal 1:1 dönüşüm ve 250 g paket örneği var. Gerçek satın alma verimi, ürün etiketi ve paket büyüklüğü doğrulanmadı.

| S13 girdileriyle deneme | Malzeme sayısı | Tariflerden tuz (g) | Yulaf (g) |
|---|---:|---:|---:|
| İlk hafta | 20 | 25/3 | 375 |
| 6. gün yenilendi | 21 | 25/3 | 375 |
| 7. gün yenilendi | 20 | 95/12 | 390 |

İlk beş günün her birinde diğer altı günü sabit tutan farklı bir içerik kısa listede bulunamadı. Üç geçerli haftanın 61 malzeme toplamı, geçici SQLite kataloğundaki `recipe_items`, `recipes` ve `foods` satırları ayrı okunarak yeniden hesaplandı. Tümü eşleşti. Bu tek seferlik karşılaştırma aynı katalog girdilerini kullanır. [Hafta testleri](../tests/test_menu_week.py) elle hesaplanmış çorba, cacık ve doğrudan besin katkılarını, [malzeme testleri](../tests/test_menu_shopping.py) farklı kaynakları, kesirli porsiyonu ve paket sınırının iki yanını denetler.

**S16 · Aramayı durdurma.** [Arama motorundaki](../app/engine/menu_search.py) `SearchControl`, iptal için örneğin `threading.Event.is_set` ve süre için `time.monotonic() + saniye` kabul eder. Aynı bitiş zamanı tüm günlere, doğrulamaya ve yenilemeye iletilir. İptalde `CancelledError`, süre dolduğunda `TimeoutError` oluşur. Tam tarama, hiç aday döndürmeyen erken eleme ve son onay sırasında yarım sonuç sunulmaz. Denetim işlem adımları arasında yapılır. Devam eden tek bir SQLite çağrısını veya kopyalama işlemini anında durdurmaz.

**Çalışma kaydı.** 04:40–04:48 TSİ arasında geliştirme ve ilk karşılaştırmalar 8 dakika sürdü. Ayrılan toplam süre 10 dakikaydı. İlk hedef tek gün yenileme ve alışveriş listesiydi. 04:44'te M09 denetimi eklendi. M09'un Python tarafı sınandı. Masaüstü taslağının korunması, A4 bağımsız incelemesi ve editör onayı açık. Sonraki iş, önizlemeyi editörde göstermeden önce vaka ve katalog değişiminde geç dönen sonuçları sınamak.

Son kontroller 04:51 TSİ'de tamamlandı. Testlerle birlikte geçen süre yaklaşık 11 dakika. Windows ve Python 3.13.16 üzerinde geçici kökte 1410 pytest testi ve 58 ek kurulum, yedekleme ve v3 testi geçti. Edge ile 24 masaüstü testi ve Rust ile bir Python bağlantı testi geçti. Bu son iki kontrol mevcut masaüstü akışlarını kapsar. Haftalık örnek konsolda sınandı.

### 30 Aralık 2026 · S17 masaüstü günlük önizlemesi

**Kapsam.** [Menü editöründeki günlük deneme](desktop.md#günlük-menü-oluşturma) hastalık profili kullanmadan, elle girilen hedeflerle çalışır. Yeni satırlar için kahvaltı, öğle, akşam ve ara öğün grupları tanımlandı. Kullanıcı her gruptan izin verdiği besin ve gramları seçer. Kilitli öğünde mevcut tarifler ve kayıtlı satır referansları korunur. Kilitli öğünlerin katkısı tek başına bağlayıcı üst sınırı aşıyorsa öğün sıraları, miktar ve sınır gösterilir.

**İstek ve onay.** Her Tauri çağrısında yeni bir Python süreci başlar. [Masaüstü servisi](../app/services/desktop_menu.py) v3 danışanı açıksa güncel sürümü denetler. Canlı satırlar ve tüm adaylar aynı salt okunur SQLite işlemi içinde çözülür. İzinli içerik, aktif gün, vaka, hedef, kilit, açık taslak ve önerilerin değişip değişmediği bir SHA-256 özetiyle karşılaştırılır. Özet bir yetkilendirme aracı değildir. Uygulama çağrısı açık onay ister, adayları baştan hesaplar ve yalnız doğrulanan sıradaki öğünleri döndürür. Sonraki plan kaydı ayrı bir işlemdir. Önizleme ile kalıcı kayıt arasında katalog kilitlenmez.

**Arama.** Enerji, protein, toplam karbonhidrat ve yağ sırasıyla değerlendirilir. Dört ögenin de tam olması gerekir. Birleşim sınırı 25.000, istek başına süre sınırı 10 saniyedir. Seçenekler veya hedefler değişince önceki onay temizlenir. [React paneli](../desktop/src/MenuGenerator.tsx) geç dönen yanıtları dikkate almaz. İptal edilen aramanın işletim sistemi süreci hemen sonlanmayabilir. Arama hedefleri yalnız panelde kullanılır ve kayıtlı hedeflerin üzerine yazılmaz.

**Kontrol sonuçları.** Örnek hedeflerde hiçbir aralık zorunlu işaretlenmediğinde 8 × 8 × 24 = 1536 birleşim, 12 farklı içerik ve üç aday elde edildi. [Python testleri](../tests/test_desktop_menu.py) bu üç adayın dört toplamını ham SQLite satırlarından kesirlerle ayrıca hesapladı. Hepsi eşleşti. İkinci adayın enerjisi 1745,82 kcal. Protein 71,858 g ile kurgusal 80–90 g aralığının altında. Bu örnek hedefe yakınlık ile zorunlu aralığı sağlamanın farklı sonuçlarını gösterir.

| Senaryo | Deneme sonucu |
|---|---|
| M05 | Kilitli çorba tek başına kurgusal üst sınırı aştığında üretim durdu. |
| M10 | [Tarayıcı testinde](../desktop/tests/menuGenerator.spec.ts) danışan değişiminden sonra eski aday gösterilmedi. Bekleyen onay elle düzenlenmiş satırları değiştirmedi. |
| M11 | Hedef değişikliği, tarif revizyonu ve gösterilmeyen bir besinin adındaki değişiklik eski onayı geçersiz kıldı. |
| M13 | Yerel Windows geliştirme derlemesinde ikinci alternatif uygulandı, tek adımda geri alınıp yinelendi ve ayrı plan olarak kaydedildi. Uygulama yeniden başlatılıp geçici profildeki kurgusal v3 danışan açıldığında 11 satırın gramları ve enerji toplamı eşleşti. |

**Çalışma kaydı.** Önizleme ve kabul denemeleri için 12 dakika ayrıldı. 04:53–05:04 TSİ arasında yaklaşık 11 dakika geçti. 1416 Python testi, 58 ek kurulum ve yedekleme testi, 28 tarayıcı testi ve bir Rust testi geçti. Kurulum paketi dağıtılmadı. A4 için bağımsız bilimsel inceleme, ürün ve alerjen doğrulaması açık. Sonraki iş, katalogdan kullanıcı seçimiyle yeni besin ve tarif alternatifleri tanımlamak.

### 30 Aralık 2026 · S18–S20 katalog ve kişisel seçimler

**Kapsam ve yöntem.** [Katalog seçimi](desktop.md#katalogdan-öğün-kurma) ile mevcut gruplar genişletilebilir, yeni gruplar kurulabilir veya tek satır değiştirilebilir. [Python servisi](../app/services/menu_choices.py) tarifin kayıtlı son ağırlığını ve porsiyon sayısını kullanır. SQLite içinde tarif kimliğine göre sıralı malzemeleri okur. Kullanıcıya tarifin tamamını gösterir. Porsiyonu editörün dört ondalıklı net gramına tam çeviremiyorsa aramayı durdurur. Önizleme yalnız açık aramadaki tercihleri kullanır. Dört hedefin uzaklığı eşit olduğunda, doğrudan veya tarifte yer alan farklı tercihlerin sayısı önceliği belirler.

**Şablon denemesi.** Peynirli kahvaltı, Bakliyat ve tahıl, Piyaz ve salata birlikte 16 × 16 × 8 = 2048 birleşim ve 32 ayrı içerik verdi. Zorunlu sınırı olmayan örnek hedeflerde ilk üç adayın enerjisi 1584,12, 1579,12 ve 1578,32 kcal oldu. Üçü de 1750 kcal örnek hedefinin altında. Şablonlar USDA kayıtlarına dayanır. Yöresel ürün eşdeğerliği veya klinik uygunluk doğrulanmadı.

| Senaryo | Kurgusal denemede gözlenen |
|---|---|
| M06 | Çorbadaki sofra tuzu (FDC 173468) dışlandığında üç porsiyon seçeneği elendi. Sabit satırdaki çakışma aramayı durdurdu. Denetim aynı FDC kimliği ve tek katmanlı tariflerle sınırlı. |
| M08 | Dört ondalıklı gramla temsil edilemeyen tarif porsiyonu reddedildi. Katalogdaki ev ölçüsü için ayrı kontrol gerekiyor. |
| M11 ve M14 | Değişen tarif sürümü yeni eklemeyi durdurdu. Arşivdeki sabit tarifin eski sürümü, aynı öğünde başka bir satır değişip tekrar kaydedildiğinde korundu. |
| M13 | Windows geliştirme derlemesi yeniden açıldığında 11 satır ve 1745,82 kcal eşleşti. 150 g bulgur yerine 275 g çorba seçildi, diğer 10 satır korundu. Geri al ve yinele denendi. İkinci plan sürümü kaydedildi. |

**Çalışma kaydı.** 15 dakika ayrıldı. 05:08–05:22 TSİ arasında yaklaşık 14 dakika geçti. 1435 Python, 58 ek kurulum ve yedekleme, 30 tarayıcı ve bir Rust testi geçti. Bağımsız bilimsel inceleme ve alerjen doğrulaması açık.

### 30 Aralık 2026 · S21 katalogdaki ev ölçüleri

**Kayıtlı ölçünün denetimi.** [Ölçü seçimi](desktop.md#kayıtlı-ölçü-kullanma) aynı besindeki etiket, gram, kaynak ve sürüm bilgisine bağlı. SQLite sorgusu `portions` ile `sources` tablolarını besin kimliğine göre okur. Python bu bilgileri önizlemede ve uygulamada yeniden karşılaştırır. Kullanıcının katsayısı tüm ölçünün gramıyla çarpılır. Etiketteki sayı tekrar çarpılmaz. Dört ondalıklı net grama tam dönüşmeyen ölçü reddedilir. Kişisel ölçülerin fiziksel doğruluğu araştırılmadı. Kayıtlı ölçüsü olmayan besin için net gram girişi sürer. Plan kaydı net gramı saklar.

**M08.** Sabit USDA arşivindeki besin 172688, ölçü 91108 için beklenen enerji 252 × 32 / 100 = 80,64 kcal. [Python sınır denemesi](../tests/test_desktop_menu.py) kurgusal üst sınır 80,6399 iken dilimi reddetti, 80,64 iken kabul etti. Katalogda ölçü değiştiğinde seçilmeyen seçenek de önceki onayı geçersiz kıldı. Birim değişikliğinde önceki miktar, adım ve onay [tarayıcıda](../desktop/tests/menuGenerator.spec.ts) temizlendi. Windows uygulamasında 1,5 dilim 48 g olarak uygulandı. Diğer 10 satır aynı kaldı ve geri alma ilk miktarı getirdi. Ev ölçüsüne en yakın değeri seçen otomatik yuvarlama uygulanmıyor.

**Dört zorunlu aralık.** [Kurgusal üç öğünlü örnekte](desktop.md#dört-zorunlu-aralıkla-deneme) 1536 birleşimden 1532 tanesi en az bir sınırı aştı. Kalan dört birleşim iki ayrı içerik verdi. Gösterilen iki adayın dört toplamı da `food_nutrients` satırlarından kesirlerle yeniden hesaplandı. Sekiz karşılaştırmanın tamamı eşleşti. Bu deneme besin verilerinin bilimsel doğruluğunu veya hedeflerin uygunluğunu değerlendirmez.

**Çalışma kaydı.** M08 için 10 dakika ayrıldı. 05:22–05:30 TSİ arasında yaklaşık 8 dakika geçti. Geçici profillerde 1440 Python testi, 58 ek kurulum, yedekleme ve v3 testi, 31 Edge testi ve bir Rust bağlantı testi geçti. Geliştirme derlemesi sınandı. Kurulu paketin doğrulaması ve A4 bağımsız incelemesi açık. Sonraki teknik iş, günlük ve öğün bazlı kısıtların çakışma nedenlerini menü üretilmeden önce göstermek.

### 30 Aralık 2026 · S22–S23 öğün sınırları ve çözümsüz günler

**S22.** [Öğün sınırları](desktop.md#öğün-sınırları) enerji, protein, toplam karbonhidrat ve yağ için isteğe bağlıdır. Kullanıcı bir sınır yazarsa bu sınır bağlayıcıdır ve eşitlik kabul edilir. [Python ön kontrolü](../app/services/menu_limits.py) öğünlerin alt sınırları toplamını zorunlu günlük üst sınırla, tüm üst sınırlar biliniyorsa bunların toplamını zorunlu günlük alt sınırla karşılaştırır. Bu işlem için katalog gerekmez. İkinci kontrolde salt okunur işlemde çözülen sabit öğünün iki sınırı da gerçek değerine eşitlenir. Yalnız bir satır değişecekse kalan satırların toplamı alt sınırı yükseltebilir. Yeni satırın katkısı aramada hesaba girer. Eksik katkı sıfır kabul edilmez.

**S23.** [Aday çıkmadığında](desktop.md#aday-çıkmadığında) dışlanmayan seçeneklerin her öge için bilinen en düşük ve en yüksek değerleri alınır. Gün için her öğünün alt ve üst uçları ayrı toplanır. Bir öğünde o ögenin hiçbir değeri tam değilse günlük aralık gösterilmez. Yalnız sınırın kesin olarak dışında kalan aralıklar raporlanır. Farklı ögelerin uçları farklı menülerden gelebilir. Ayrık miktar adımlarından veya birden çok sınırın etkileşiminden doğan her çözümsüzlüğün tek bir nedeni bulunamayabilir.

| Senaryo | Deneme ve kapsam |
|---|---|
| M04 | İki elle girilen kapsamda çelişki sınandı. Windows'ta kahvaltı alt sınırı 1750,0001 kcal, günlük zorunlu üst sınır 1750 kcal iken arama durdu. Birden çok hastalık profili bu deneyin dışında. |
| M05 | [Python testinde](../tests/test_desktop_menu.py) 57 kcal sabit katkı, 56 kcal üst sınırı aştı. İkinci 57 kcal satır eklenince 114 kcal eşitlik koşulu sağlandı. |
| M11 | Öğün sınırı değişince aday aynı kalsa bile eski onayla uygulama reddedildi. [Tarayıcı denemesinde](../desktop/tests/menuGenerator.spec.ts) alanlar korunurken sonuç ve onay temizlendi. |

**Bağımsız sayım.** Üç öğünün her biri için 0–3 arasındaki tam sayılardan seçilen 10 kapalı aralık, günlük 1–9 arasındaki 45 kapalı aralık ve ikinci öğün için üç durum kullanıldı. İkinci öğün serbestti, tam 2 birime kilitliydi veya en az 2 birimi sabitti. Her durumda izinli tam sayı üçlüleri doğrudan sayıldı. 135.000 karşılaştırmanın 60.900'ünde çelişki, 74.100'ünde kesişim bulundu. Ön kontrolle fark yoktu. Bu deneme tek ögedeki aralık hesabını kapsar.

**Katalog denemesi.** Kılavuzdaki örnekte günlük enerji 1700–1800 kcal, kahvaltı 400–500 kcal, öğle proteini en az 20 g ve akşam yağı en çok 25 g olarak girildi. Diğer günlük hedefler örnek değerlerde yalnız sıralama için kullanıldı. Geçici SQLite kataloğunda `food_nutrients` tablosundan kesirlerle hesaplanan 1536 birleşimin 55'i sınırları sağladı. Altı farklı içerikten gösterilen üç adayın dört günlük toplamı ve üç öğün değeri bağımsız hesapla eşleşti. İhlal sayıları da eşleşti. Bir birleşim birden fazla ihlalde sayılabilir.

| Aday | Günlük enerji (kcal) | Kahvaltı (kcal) | Öğle proteini (g) | Akşam yağı (g) |
|---|---:|---:|---:|---:|
| 1 | 1784,18 | 465,08 | 29,085 | 20,855 |
| 2 | 1781,18 | 462,08 | 29,085 | 20,855 |
| 3 | 1727,57 | 465,22 | 50,14 | 20,995 |

**Çalışma kaydı.** 12 dakika ayrıldı. 05:35–05:45 TSİ arasında yaklaşık 10 dakika geçti. Geçici profillerde 1460 Python testi, 58 ek kurulum, yedekleme ve v3 testi, 32 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesinde sonuçsuz arama, yeniden onay, alternatif uygulama, geri alma ve yeniden açma sınandı. Gerçek kullanıcı kayıtları kullanılmadı. Kurulum paketi ve klinik profil doğrulaması kapsam dışındadır.

### 30 Aralık 2026 · S24 masaüstünde haftalık menü

**Kapsam.** [Masaüstü önizlemesi](desktop.md#haftalık-menü-oluşturma) yedi ardışık gün için tek bir seçenek kümesi kullanır. Saatler, kilitler, dışlamalar, hedefler ve öğün sınırları ortaktır. [Günlük arama](../app/services/menu_preview.py) her farklı içerik için en iyi doğrulanmış gramajı tutar. Günlük ekranda ilk üçü görünür. Hafta seçiminde günlük sınırları geçen tüm farklı içerikler sıralarıyla değerlendirilir. Günlük toplamların yerine hafta ortalaması kullanılmaz. S13 deneyindeki tarihli sodyum hesabı bu akışa dahil edilmedi.

**Tekrar ve yenileme.** [Seçim işlevi](../app/services/menu_week.py) denetlenecek öğünün ilk satırını besin veya tarif kimliğiyle karşılaştırır. Yedi günde araya başka seçenekler koyarak aynı kimliği en fazla dört kez kullanmak mümkündür. Bu sınırı koruyarak ilk yedi içeriği alır. Sıralamaya göre en fazla 5.040 diziliş içinde art arda tekrar içermeyen ilkini seçer. Yenilemede önceki yedi içerik dışarıda kalır. Diğer altı günün arasına girebilen ilk yeni içerik seçilir. Alternatif yoksa mevcut hafta kalır.

**Kayıt ve veri sınırı.** [Hafta servisi](../app/services/desktop_week.py) yenileme ve uygulamada ortak aramayı tekrarlar. Danışan, vaka sürümü, tarih, girdiler, katalog seçenekleri, seçilen günler ve malzemeler önceki önizlemeyle karşılaştırılır. Malzeme adları salt okunur katalog işleminde FDC kimliği, kaynak sürümü ve hazırlama biçimiyle eşleştirilir. Tarifin katkısı bitmiş verime göre kesirle hesaplanır. Şema değişmedi. Editörde tek gün ve tarih bir adımda uygulanır. Tüm haftanın kaydı ve ayrı gün hedefleri açık.

| Deneme | Sonuç |
|---|---|
| M01 ve M15 · 30 Aralık–5 Ocak | Varsayılan üç öğün ile 1.536 birleşim, 12 farklı içerik ve yedi gün elde edildi. [Sınır testinde](../tests/test_desktop_menu.py) ilk ve yenilenmiş haftanın her günü 1.300–2.000 kcal, her kahvaltı 380–550 kcal koşulunu sağladı. Bunlar kurgusal test girdileridir. |
| Tekrar ve tek gün | [Bağımsız sayım](../tests/test_menu_week.py) üç kimliğin 7–10 aday arasındaki 202 dağılımını, ardışık tekrar içermeyen 192 diziyle karşılaştırdı. 130 dağılımda hafta kurulabildi. Bu haftaların 910 tek gün yenilemesinde diğer altı gün ve iki komşu koşulu sınandı. |
| Toplamlar ve alışveriş | Örnek hedefleri yalnız sıralamada kullanan denemede SQLite kaynak satırlarından kesirle hesaplanan 56 günlük değer ilk ve yenilenmiş haftayla eşleşti. Yedinci gün 1.740,07 kcal değerinden 1.690,07 kcal değerine geçti. İki listede de 13 malzeme vardı. Toplam net gram 9.092 ve 9.067 oldu. |
| Tarif katkıları | Windows geliştirme derlemesinde öğleye birer porsiyon kurgusal mercimek çorbası eklenince 18 malzeme listelendi. Tarif 1 v1 kaynaklı yedi ayrı 5/6 g tuz katkısı toplam 35/6 g verdi. Ekranda ≈5,83 g gösterildi. Yenileme ve 12 satırlık günü uygulama sonrasında katalog değişmedi. |
| M09–M11 · Geç ve eski sonuçlar | [Edge testleri](../desktop/tests/menuGenerator.spec.ts) iptalden sonra dönen haftayı reddetti. Python başka danışan veya yeni vaka sürümünde eski seçimi reddetti. Windows geliştirme derlemesinde geçici katalogdaki bir besin adı değişince uygulama durdu, onay temizlendi ve editör boş kaldı. |
| M13 · Editör | Windows geliştirme derlemesinde son gün yenilendi, liste incelendi, 11 satır uygulandı, geri alındı ve yinelendi. Katalog dosyasının baytları aynı kaldı. Edge testinde plan tarihi de satırlarla birlikte geri alındı. Kalıcı hafta kaydı denenmedi. |

**Sonuçsuz aramalar.** [Sınır açıklaması](../app/services/menu_limits.py) bir aralığın altında ve üstünde kalan eksiksiz birleşimleri sayar. Alt ve üst ihlaller aynı aralıkta birbirini dışlar. İki sayı pozitif ve toplamları tüm eksiksiz birleşimlere eşitse hiçbir miktar aralığa girmemiştir. Her aralık ayrı ayrı sağlanıyor ve aday çıkmıyorsa bu kez ortak bir gün bulunamadığı açıklanır. Birden fazla çelişki varsa bunların en küçük kümesi aranmaz.

**Çalışma kaydı.** Haftalık masaüstü çalışmasının başlangıcından son Windows denemesine kadar 12.15–12.27 TSİ arasında yaklaşık 12 dakika geçti. Önceden ayrılmış süre belirtilmedi. Geçici profiller ve kurgusal girdiler kullanıldı. Denemeler yazılımın aritmetiğini, seçimi ve editör davranışını kapsar. Kaynağın bilimsel geçerliliği, bağımsız klinik inceleme ve kurulu paket doğrulaması açık.

### 30 Aralık 2026 · S25 yedi günü birlikte kaydetme

**M11 ve M13.** [Haftalık arşiv](client-workspace.md#haftalık-menü-arşivi) aynı UTC kayıt zamanını paylaşan yedi özgün v3 planını birlikte okur. [Python servisi](../app/services/workspace.py) menüleri doğrular ve yazma kilidi altında vaka sürümüne tekrar bakar. Yedi INSERT aynı SQLite işlemi içindedir. [Otomatik denemelerde](../tests/test_desktop_menu.py) dördüncü yazmadan sonra oluşturulan hata ve yedinci yazmanın ardından süre aşımı tüm eklemeleri geri aldı. Önizlemeyle yazma arasında vaka değişince kayıt yapılmadı. Aynı gönderimin tekrarı ikinci hafta üretmedi. Günlük yedekleme hatasında kaydedilen günler korundu.

**M14 ve M16.** Geçici Windows profilinde bir günü yenilenen hafta kaydedildi. Geliştirme derlemesi kapatıldı. Geçici besin kataloğu erişim dışına alındı. Yeniden açılan arşivden 18 malzeme, yedi çorba katkısı ve 5 Ocak gününün 12 satırı okundu. Arşivi okuduktan sonra danışan dosyası baytları aynı kaldı. Tek danışan yedeğinden dönüşte yeni kayıt kimliklerine rağmen içerikler eşleşti. [Parolalı yedek denemesinde](../prototypes/check_v3.py) ayrı dizine açılan yedi planın günleri, toplamları ve malzeme katkıları kaynakla eşleşti.

**Çalışma kaydı.** 12.32–12.41 TSİ arasında yaklaşık dokuz dakika geçti. Önceden ayrılmış süre belirtilmedi. Şema değişmedi. Kayıtlı karşılaştırma hedefleri her güne taşınır. Hangi arama koşullarının zorunlu olduğu saklanmaz. Tarih bazında farklı hedefler ve klinik doğrulama açık.

### 30 Aralık 2026 · S26 haftalık A4 çıktısı

[Çıktı önizlemesi](desktop.md#haftalık-planı-ve-alışveriş-listesini-yazdırma) kayıtlı yedi gün ile alışveriş listesini ayrı gösterir. Gün ekranı ve PDF aynı sayı biçimini kullanır. Net gramlar kayıttan gelir. Menüde günlük enerji ve makro toplamları gösterim için yuvarlanır. Çıktı sırasında açık editör, düğmeler ve danışan kimliği yazdırma alanına alınmaz. Hafta başlığını kullanıcı belirler.

| Geçici arşivle Windows WebView2 denemesi | Günlük planlar | Alışveriş listesi |
|---|---:|---:|
| Çorbalı örnek, 18 malzeme | 7 sayfa | 2 sayfa |
| İlk güne 78 uzun kurgusal satır eklendi, 96 malzeme | 12 sayfa | 9 sayfa |

Uzun listede görülen boş son sayfa için beş baskı düzeni karşılaştırıldı. Hücrelerin dikey boşluğu 5 pikselden 4 piksele indirildi. Son derlemede dört PDF'nin toplam 30 sayfasında A4 boyutu ve boş sayfa bulunmadığı denetlendi. Uzun plan ve listede 78 satırın her kimliği birer defa bulundu. Türkçe harfler, yedi tarif satırı ve toplam 35/6 g tuz katkısı metinden kontrol edildi. [Edge testleri](../desktop/tests/menuGenerator.spec.ts) ayrıca tarihlerin sayfa başında kalmasını, çıktı türü ayrımını, yazdırma çağrısını, uzun satırları ve arşive dönüşü kapsar.

**Çalışma kaydı.** 12.42–12.49 TSİ arasında yaklaşık yedi dakika geçti. Ayrılan süre önceden belirtilmedi. PDF metin denetimi için yalnız geçici dizinde pypdf kullanıldı. Projeye bağımlılık eklenmedi. Bu deneme geliştirme derlemesini ve WebView2 PDF çıktısını kapsar. Fiziksel yazıcı, kurulu paket ve bilimsel geçerlilik değerlendirilmedi.

### 31 Aralık 2026 · S27 tarihe özel hedefler ve sabit günler

[Haftalık menüde](desktop.md#haftalık-menü-oluşturma) her tarihe ayrı hedef ve zorunluluk tanımlanabilir. [Python servisi](../app/services/desktop_menu.py) aynı hedef ve kuralları kullanan günler için adayları bir kez hesaplar. Bir günün adayı yoksa ilk başarısız tarihi ve o güne ait sayımları gösterir. Denetlenen öğünün ilk satırındaki bir besin veya tarif için haftalık üst sınır 1–4 gündür. Art arda tekrar yasağı sürer.

[Toplu yenileme](../app/services/menu_week.py) sabit günlerin satırlarını ve gramajlarını korur. Diğer tarihlerde o tarihin önceki içeriğini eler. En az seçeneği olan tarihten başlayarak yedi farklı içerik arar. Gerekirse önceki seçime dönüp başka bir adayı dener. Bir günün aday sırası başka bir günün sırasıyla karşılaştırılmaz. Tüm serbest günleri değiştirecek çözüm yoksa önceki hafta kalır. [Küçük örneklerde](../tests/test_menu_week.py) olası dizilişler tam sayımla karşılaştırılır. Çözüm bulunan örneklerde en az bir günü serbest bırakan 127 sabitleme seçimi sınanır.

**M09 ve M11.** [Edge denemesinde](../desktop/tests/menuGenerator.spec.ts) tek veya toplu yenilemeden vazgeçmek önceki haftayı da kapatıyordu. Düzeltmeden sonra arayüz bekleyen isteğin yanıtını yok sayıyor. Önizleme ve sabit günler korunuyor. Başlangıç tarihi değişirse onay ve önceki seçim temizleniyor. [Arşiv](client-workspace.md#haftalık-menü-arşivi) her günün karşılaştırma hedeflerini saklıyor. Sabitleme ve zorunluluk seçimleri arama oturumunda kalıyor.

**M13 ve M15.** Geçici Windows profilinde Edge arayüzü doğrudan Python servisine bağlandı. 30 Aralık 2026–5 Ocak 2027 haftasında 31 Aralık için 1.690,5–1.800 kcal kurgusal aralığı kullanıldı. 31 Aralık ve 3 Ocak sabit tutuldu. Diğer beş tarihin içeriği değişti. Kaydedilen haftanın 28 toplamı, karşılaştırma hedefleri ve 13 malzemenin miktarları ile katkıları önizlemeyle eşleşti. PDF yedi sayfaydı. Katalog dosyasının baytları değişmedi.

**Çalışma kaydı.** Bu oturumda incelemenin başlangıcından bütünleşik denemenin sonuna kadar 01.05–01.10 TSİ arasında yaklaşık beş dakika geçti. Önceki oturumun süresi ve ayrılan süre bilinmiyor. Deneme yazılım davranışını kapsıyor. Kurulu paket, fiziksel yazıcı ve bağımsız klinik doğrulama kapsam dışında.

### 31 Aralık 2026 · S28 haftalık yenilemeyi karşılaştırma ve geri alma

**Plan.** Son yenilemede değişen günleri, öğün satırlarını, toplamları ve alışveriş miktarlarını göster. Tek adımda geri alma ve yinelemeyi açık önizleme ile sınırla. Sabit günlerin yanlışlıkla değişmesini ve eski bir seçimin kayda gitmesini M09, M11 ve M13 senaryolarıyla denetle. Arayüz, test ve geçici profil denemesi için 10 dakika ayrıldı.

**M09 ve M11.** [Karşılaştırma ekranı](desktop.md#yenilemeyi-karşılaştırma-ve-geri-alma) aynı arama içindeki iki haftayı oturum belleğinde tutar. [Gün seçimi](../desktop/src/WeekChanges.tsx) her tarihi yalnız kendi önceki aday sırasıyla karşılaştırır. Alışverişte FDC numarası ile kaynak ve hazırlama bilgisi birlikte eşleştirilir. Python’un ürettiği tam miktarlar karşılaştırılır. Örneğin 1/3 g ve 331/1000 g ekranda yaklaşık 0,33 g görünse de değişiklik listelenir. [Edge testleri](../desktop/tests/menuGenerator.spec.ts) ayrıca aynı FDC numarasıyla farklı kaynakları, sabit günleri, sonuçsuz ve iptal edilmiş yenilemeyi, geciken yanıtı ve katalog değişikliğini kapsar.

**M13.** [Editör](../desktop/src/MenuGenerator.tsx) geri alırken veya yinelerken menüleri, alışveriş listesini ve seçimi birlikte değiştirir. Bu işlemde SQLite yazımı yoktur. Uygulama ve kaydetme sırasında Python seçimi yeniden doğrular. Önizlemeyi kapatmak geçmişi temizler. Arşivdeki kayıtlar kalır.

**Geçici profil denemesi.** 900 piksel genişliğindeki Edge arayüzü doğrudan Python servisine bağlandı. S27 örneğindeki iki gün sabit tutuldu. Diğer beş günün 15 satırı değişti. Arayüzdeki satır sayıları, 40 önce ve sonra değeri ve miktarı değişen beş malzemenin sayısı servis yanıtlarıyla eşleşti. Ayrı geçici profillerde bir kez geri aldıktan sonra, bir kez de yineledikten sonra kayıt yapıldı. İki denemede de arşivdeki 28 toplam, hedefler ve 13 malzemenin miktarları ile katkıları seçili haftayla eşleşti. PDF çıktıları yedişer sayfaydı. Katalog dosyalarının baytları değişmedi. Bu kontroller klinik geçerliliği ve kurulu paketi kapsamaz.

**Çalışma kaydı.** 01.21–01.27 TSİ arasında arayüz, testler ve geçici profil denemeleri için ayrılan 10 dakikanın yaklaşık 6 dakikası kullanıldı. 1.488 Python testi, 60 ek kurulum ve yedekleme testi, 45 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı.

### 31 Aralık 2026 · S29 haftayı engelleyen tarihleri açıklama

**Plan.** Tek tek günlerde aday bulunmasına rağmen haftanın kurulamadığı veya yenilenemediği durumları incele. İçerik sayısını, tekrar üst sınırını ve art arda tekrar koşulunu ayır. Açıklamaları küçük örneklerde bağımsız tam sayımla denetle. Çözülebilen haftaların sırasını ve sonuçsuz yenilemede önceki haftayı koru. Uygulama, testler ve geçici profil denemesi için 10 dakika ayrıldı.

**Tarihler nasıl belirleniyor?** [Haftalık seçim servisi](../app/services/menu_week.py) günlere özel adaylar veya yenileme için en fazla 127 boş olmayan tarih grubunu inceler. Önce az gün içeren gruplara, eşitlikte takvim sırasına bakar. Sabit tarihlerde yalnız seçili içerik kalır. Yenilenecek her tarihten kendi eski içeriği çıkarılır. Tek gün yenileme diğer altı tarihi sabit tutar. İlk oluşturmada tüm tarihler aynı seçeneklere sahipse ortak adaylar üzerinden doğrudan sayım yapılır.

1. Tarih grubundaki farklı içerik sayısı gerekli gün sayısından küçükse bu tarihler birlikte doldurulamaz. Gramaj ve öğün içindeki satır sırası farklı içerik oluşturmaz.
2. Denetlenen öğünün ilk satırındaki her besin veya tarif için farklı içerik sayısı ile haftalık tekrar üst sınırının küçüğü alınır. Toplam, doldurulabilecek gün sayısı için bir üst sınırdır.
3. Aynı seçenek için mümkün olan ilk tarihi alıp bitişik tarihi atlayarak kullanılabilecek en fazla gün sayısı bulunur. Bu sayı ikinci adımdaki sınırı daha da düşürebilir. Örneğin iki ardışık tarihte ilk satır için tek bir seçenek varsa ikisi birden doldurulamaz.

Üst sınır yeterli görünse de tam diziliş bulunamayabilir. Bu nedenle arama sürer. Bu üç kontrolün açıklayamadığı bir çelişkide tek bir tarih veya kural sorumlu gösterilmez. [Masaüstü servisi](../app/services/desktop_week.py) ilk oluşturmada hatayı, yenilemede ise [açıklamayı ve korunmuş haftayı](desktop.md#hafta-oluşmadığında-veya-yenilenemediğinde) döndürür. Önceki seçim ve katalog doğrulaması yenilemeden önce yapılır. Süre aşımı ve iptal ayrı kalır.

**Bağımsız denetim.** [Otomatik testler](../tests/test_menu_week.py) 300 kurgusal örnekte bildirilen tarih gruplarını tam sayımla sınar. Ek denemede sabit başlangıç değeri 291226 ile 4.000 küçük örnek oluşturuldu. Altı farklı kimliğin ikili birleşimlerinden her gün için bir ila üç seçenek seçildi. İlk satır sırası değiştirildi ve tekrar üst sınırı 1–4 gün arasında seçildi.

| İşlem | Geçerli seçim | Belirli tarihlerde engel | Birleşik koşullar nedeniyle sonuç yok |
|---|---:|---:|---:|
| 4.000 hafta oluşturma | 1.871 | 1.902 | 227 |
| 1.871 haftada yenileme | 173 | 1.674 | 24 |

Sunulan seçimler bağımsız olarak denetlendi. Sonuç alınamayan her örnekte belirtilen tarih grubundaki tüm dizilişler, belirli bir tarih grubu verilmediyse yedi günün tamamı kontrol edildi. Çelişen sonuç bulunmadı. Bu dağılım kurgusal örnek kümesine aittir.

**Geçici profil denemesi.** Edge ve Python birlikte çalışırken haftalık tekrar sınırı iki gün olan üç akşam seçeneğiyle en fazla altı gün doldurulabildiği gösterildi. Kahvaltı seçilince ilk iki günün art arda tekrar sorunu açıklandı. 31 Aralık ve 3 Ocak için aynı 1.746,82 kcal kurgusal hedefi zorunlu tutulunca tek içerik kaldı. Yalnız 31 Aralık için bu hedef korunarak hafta oluşturuldu. Toplu yenileme o günü işaret etti ve mevcut haftayı korudu. 31 Aralık ve 3 Ocak sabitlenince diğer beş gün değişti. Kayıt ve yeniden açma sonrasında 28 toplam ve 13 malzemenin katkıları eşleşti. Deneme kurulu paketi veya klinik uygunluğu kapsamaz.

**Çalışma kaydı.** 01.40–01.47 TSİ arasında uygulama, testler ve geçici profil denemeleri için ayrılan 10 dakikanın yaklaşık 7 dakikası kullanıldı. 1.498 Python testi, 60 ek kurulum ve yedekleme testi, 45 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. SQLite şeması ve klinik kurallar değişmedi.

### 31 Aralık 2026 · S30 masaüstünde çiğ alım ve paket hesabı

**Plan.** S15 hesabını haftalık önizleme ve arşivden açılan alışveriş listesine bağla. Kurgusal ölçüm dayanağı olmadan dönüşüm yapma. Hesabı yalnız açık listede tut ve arşivden alınan alışveriş çıktısında kaynağını göster. Paket sınırını, tarif katkılarını, katalog değişimini ve çevrimdışı arşivi denetle. Uygulama ve denemeler için 12 dakika ayrıldı.

**Hesap ve kayıt sınırı.** [Masaüstü servisi](../app/services/desktop_week.py) önizlemede seçimi ve katalog girdilerini doğrular. Arşivde aynı danışanın ilk yedi sürümünü okur. Her iki durumda da [alışveriş motoru](../app/engine/menu_shopping.py) net miktarı doğrudan besin ve tarif katkılarından toplar. Kullanıcı ölçümü yalnız eşleşen FDC numarası, kaynak sürümü ve hazırlama biçimi için kullanılır. Girdi miktarları pozitif ondalık sayıdır. Hesap kesirle yapılır. Bir paketteki gram bilinmiyorsa paket adedi verilmez. SQLite şeması ve kayıt biçimi değişmedi.

[Alışveriş ekranında](desktop.md#çiğ-alım-ve-paket-hesabı) alan değişikliği sonucu temizler. Hafta seçimi değişirse bekleyen eski yanıt kullanılmaz. Ölçümler arşive yazılmaz. [Çıktı önizlemesi](../desktop/src/ArchivedWeek.tsx) açıldığı sırada tamamlanan hesapları alışveriş listesinde dayanaklarıyla gösterir. Yedi günlük plan sayfalarına bu bilgiler eklenmez.

**M08, M11 ve M14.** [Python testleri](../tests/test_desktop_menu.py) 125 g paket eşiğinin iki yanını ve tam eşitliği, küçük pozitif miktarı, geçersiz ölçümleri, değişen kataloğu ve çevrimdışı arşivi kapsar. Yedi çorba porsiyonundan gelen 35/6 g tuz için kurgusal 4 g çiğ ve 3 g hazır ölçümüyle 70/9 g bulundu. 7,7777 g paket ile iki paket gerekti. Ek denemede 301226 başlangıç değeriyle 1.000 kurgusal haftanın her gününde doğrudan ve tariften gelen katkılar birlikte kullanıldı. Çiğ gramlar tam sayılarla çapraz çarpım yoluyla doğrulandı. Her denemede hesaplanan paket sayısı miktarı karşıladı ve bir eksik paket yetersiz kaldı.

**Geçici profil denemesi.** 900 piksel genişliğindeki Edge arayüzü Python servisine bağlandı. 1.150 g pişmiş pirinç için kurgusal 75 g çiğ ve 180 g hazır ölçümüyle 2875/6 g çiğ alım ve 250 gramlık iki paket hesaplandı. Geçici katalog erişim dışındayken aynı ölçüm arşivden açılan haftada aynı sonucu verdi. Katalog ve arşiv dosyalarının baytları hesap sırasında değişmedi. Yedi günlük plan yedi sayfa, 13 malzemeli alışveriş listesi bir sayfa çıktı. Bunlar yazılım denemeleridir. Gerçek ürün verimi, etiket, fiziksel yazıcı, kurulu paket ve klinik uygunluk değerlendirilmedi.

**Çalışma kaydı.** 02.50–02.57 TSİ arasında uygulama ve denemeler için ayrılan 12 dakikanın yaklaşık 7 dakikası kullanıldı. 1.500 Python testi, 60 ek kurulum ve yedekleme testi, 47 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı.

### 31 Aralık 2026 · S31 haftalık alışveriş maliyeti

**Plan.** Önizlemede ve arşivde paket başına TL fiyatını bölge, tarih ve kaynakla gir. Yalnız fiyatı bilinen malzemelerin ara toplamını göster. Listenin tamamı fiyatlandırılınca haftalık toplamı alışveriş çıktısına da ekle. Kuruş hassasiyetini, eksik fiyatları, düzenleme ve çevrimdışı kullanım durumlarını denetle. Uygulama ve denemelere 12 dakika ayrıldı.

**Hesap.** [Python servisi](../app/services/desktop_week.py) S30 ölçümünden gereken tam paket sayısını hesaplar. TL fiyatında virgül veya nokta ile en çok iki ondalık basamak kabul eder. Kuruşu tam sayıya çevirir ve paket adediyle çarpar. Tutarlar arayüze metin olarak ulaşır. [Alışveriş ekranı](../desktop/src/WeekShopping.tsx) kuruşları `BigInt` ile toplar. Açıkça girilmiş sıfır fiyat hesaba katılır. Bilinmeyen fiyat varsa tutar yalnız ara toplamdır. [Arşiv çıktısı](../desktop/src/ArchivedWeek.tsx) alışveriş sayfalarında fiyat bilgisini ve kapsamı gösterir. Ölçüm ve fiyat kaydedilmez. SQL ve şema değişmedi.

**Denetim.** [Python testleri](../tests/test_desktop_menu.py) paket sınırını, hatalı tarih, tutar, para birimi ve kaynak girişlerini, büyük tutarları ve çevrimdışı hesabı kapsar. [Edge testleri](../desktop/tests/menuGenerator.spec.ts) iki ayrı kaynaktaki aynı besini, sıfır ve eksik fiyat ayrımını, alan değişikliklerini, yenilemeyi ve alışveriş çıktısını sınar. Ek denemede 311226 başlangıç değeriyle üretilen 10.000 fiyat ve paket sayısı çiftinin her birinde tam kuruş hesabı bağımsız `Decimal` çarpımıyla eşleşti.

**Geçici profil denemesi.** 900 piksel genişliğindeki Edge ekranı ve Python servisi birlikte çalıştırıldı. 13 malzemeden yalnız pirinç fiyatlandırıldığında iki paket × 31,45 TL için 62,90 TL ara toplam gösterildi. Katalog çevrimdışıyken aynı arşiv hesabı aynı sonucu verdi. Kalan 12 malzemeye de kurgusal fiyat girildiğinde ayrı hesaplanan 377,28 TL haftalık toplam hem ekranda hem çıktı önizlemesinde görüldü. PDF denemesinde alışveriş listesi tek fiyatla bir, tüm fiyatlarla üç sayfaydı. Yedi günlük plan yedi sayfaydı. Geçici katalog ve arşiv dosyalarının içeriği hesap sırasında değişmedi.

**Sınırlar.** Fiyatlar kullanıcı beyanıdır. Farklı tarihlerden veya bölgelerden girilen TL tutarları birlikte toplanabilir. Menü seçimi ve hedefler değişmez. Bütçe koşulu uygulanmaz. Deneme gerçek fiyat, etiket, ürün verimi, klinik uygunluk, fiziksel yazıcı veya kurulum paketi doğrulaması sağlamaz.

**Çalışma kaydı.** 03.19–03.28 TSİ arasında uygulama ve denemelere ayrılan 12 dakikanın yaklaşık 9,5 dakikası kullanıldı. 1.501 Python testi, 60 ek kurulum ve yedekleme testi, 48 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı.

### 31 Aralık 2026 · S32 haftalık bütçeyle karşılaştırma

**Plan.** Haftalık alışveriş listesine isteğe bağlı bir TL bütçesi ekle. Kalan tutarı, tam eşitliği ve aşımı ekranda ve arşivden alınan alışveriş çıktısında göster. Eksik fiyatın bütçeye uygunluk izlenimi vermesini önle. Bir kuruş farkı, eksik fiyatla kesinleşen aşımı, düzenlemeyi ve hafta değişimini denetle. Uygulama ve denemelere 10 dakika ayrıldı.

**Hesap.** [Alışveriş ekranı](../desktop/src/WeekShopping.tsx) S31 ile Python’dan gelen tutarları ve girilen TL bütçesini tam kuruşla karşılaştırır. JavaScript `BigInt` kullanır. Fiyatların tümü sıfır veya pozitif olduğundan bilinen ara toplam, tam maliyetin alt sınırıdır. Ara toplam bütçeyi aşarsa en az ne kadar aşıldığı kesindir. Eksik fiyat varken ara toplam bütçeye eşit veya altındaysa uygunluk doğrulanamaz. [Kullanım örnekleri](desktop.md#haftalık-bütçeyle-karşılaştırma) bu ayrımı gösterir.

**Kayıt ve çıktı.** Bütçe yalnız açık alışveriş listesinde karşılaştırma içindir. Menü seçimini, kaydını veya editöre uygulamayı kısıtlamaz. Hafta değiştiğinde temizlenir. [Arşiv önizlemesi](../desktop/src/ArchivedWeek.tsx) açıldığı sıradaki karşılaştırmayı yalnız alışveriş çıktısına ekler. Geçersiz bütçe girildiğinde karşılaştırma yapılamadığını bildirir. Girilen geçersiz metin çıktıya aktarılmaz. Bütçe Python’a gönderilmez. SQL ve şema değişmedi.

**Denetim.** [Edge testleri](../desktop/tests/menuGenerator.spec.ts) boş, sıfır ve geçersiz girdileri, bir kuruşluk farkları, eksik fiyatları, alan değişikliklerini, hafta yenilemeyi ve çıktı kapsamını sınar. Geçici profilde 900 piksel genişliğindeki Edge ekranı Python servisine bağlandı. Bir malzemesi fiyatlandırılan 13 satırlık listede 62,90 TL ara toplam ve 62,89 TL bütçeyle en az 0,01 TL aşım görüldü. Katalog erişim dışındayken arşivde tüm satırlar fiyatlandırıldı. 377,28 TL toplam için 400 TL bütçede 22,72 TL kaldı. 377,28 TL bütçede eşitlik, 377,27 TL bütçede 0,01 TL aşım doğrulandı. Geçici katalog ve arşiv dosyalarının baytları hesap sırasında değişmedi.

**Çalışma kaydı.** 03.29–03.36 TSİ arasında uygulama ve denemelere ayrılan 10 dakikanın yaklaşık 7 dakikası kullanıldı. 1.501 Python testi, 60 ek kurulum ve yedekleme testi, 49 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Ek denemede JavaScript’in güvenli tam sayı sınırını aşan kuruş tutarı da bağımsız hesapla eşleşti. Kurgusal denemeler gerçek ürün fiyatlarını, ölçüm doğruluğunu, klinik uygunluğu veya fiziksel yazıcıyı değerlendirmez.

### 31 Aralık 2026 · S33 günlük sodyum denemesini editöre bağlama

**Plan.** A4 için bağımsız uzman incelemesi açık. S8’in kurgusal ve tarihli sınırını kayıtlı v3 vakasının günlük aramasında isteğe bağlı kullan. Dış tuz beyanını, kaynak ve kapsam onayını denetle. M02, M05, M10, M11 ve M13 için eksik veri, kilit, vaka değişikliği, yeniden kontrol ve geri almayı sına. Uygulama ve denemeler için 12 dakika ayrıldı.

**Girdiler ve hesap.** [Editör](desktop.md#günlük-sodyum-denemesi) günlük sınırı, karşılaştırma işaretini, kaynağı ve plan dışı standart tuzu ister. [Python servisi](../app/services/desktop_menu.py) yaşı ve kayıtlı satırları aynı salt okunur işlemde güncel vaka sürümünden alır. [S8 ile ortak denetim](../app/services/menu_sodium.py) aramada dış katkıyı sınırdan düşer. Her adayın besin katkısına dış katkıyı bir kez ekleyip kesirlerle özgün sınırı kontrol eder. Günlük planın kendi toplamı değişmez. SQL şeması ve kayıt biçimi korunur.

**Kabul denemeleri.** [Python testlerinde](../tests/test_desktop_menu.py) sıfır, bilinmeyen değer ve kilitli öğün ayrıldı. Açık sınırda eşitlik reddedildi. Tarif katkısının altı porsiyona bölündüğü ayrıca doğrulandı. Kaynak, katalog, tarih veya vaka sürümü değiştiğinde eski seçim uygulanamadı. [Edge testlerinde](../desktop/tests/menuGenerator.spec.ts) tarih değişimi beyanı temizledi. Kurgusal örnek onaylanıp uygulandı, tek adımda geri alındı ve yinelendi.

**Geçici profil denemesi.** 900 piksel genişliğinde Edge ile derlenmiş arayüz Python servisine bağlandı. Üç hazır öğünde kurgusal < 1.300 mg sınırı ve 1,25 g dış tuz ile 1.536 birleşimin 69’u elendi. 12 farklı içerikten gösterilen üç adayın toplamları 1.238,75 mg, 1.112 mg ve 1.235,75 mg oldu. Katalogdaki 100 g değerlerinden bağımsız kesir hesabı bu üç sonucu doğruladı. İkinci adayın 11 satırı uygulama, geri alma ve yineleme sonrasında eşleşti. Katalog ve danışan dosyalarının baytları değişmedi.

**Tam sayım.** Aynı katalog ve dış katkıyla farklı toplamlar küçükten büyüğe dizildi. İlk, ortadaki ve son değer (956,30 mg, 1.156,40 mg ve 1.334 mg) ile her birinin 0,01 mg altı ve üstü iki işaretle sınandı. Her aramada 1.536 birleşimin toplamı ayrı hesaplandı. 18 aramada eleme ve farklı içerik sayıları tam sayımla eşleşti. Üç arama sonuçsuzdu. Çözümü olan 15 aramanın tamamı aday döndürdü. Sunulan 39 adayın hiçbirinde sodyum sınırı ihlali bulunmadı. Örneğin < 1.156,40 mg ile 779 birleşim, ≤ 1.156,40 mg ile 781 birleşim geçti.

**Sınırlar.** [Kaynak ve kapsam notları](menu-sodium.md#s33--günlük-editör-denemesi) geçerlidir. Kişisel sınırın doğruluğu ve bağımsız bilimsel inceleme açık. Kural haftaya, arşive veya editördeki sonraki değişikliklere taşınmaz. Kurulu uygulamada kabul ve klinik doğrulama yapılmadı.

**Çalışma kaydı.** 16.28–16.43 TSİ arasında uygulama ve denemeler yaklaşık 15 dakika sürdü. Ayrılan 12 dakika, küçük pozitif değerlerin gösterimi için eklenen sınamalar ve ikinci tam test turuyla aşıldı. Son turda 1.507 Python testi, 60 ek kurulum, yedekleme ve v3 testi, 51 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı.

### 31 Aralık 2026 · S34 haftanın her günü için sodyum denetimi

**Plan.** A4 bağımsız incelemesi açıkken S33 kurgusal denemesini M15 için genişlet. Sınır, işaret, kaynak ve dış tuzu her tarihle eşleştir. Hafta oluşturma, yenileme, alışveriş, uygulama ve arşivleme sırasında yedi günü doğrula. M02, M05, M11 ve M13 için eksik değer, kilit, değişen beyan ve geri almayı sına. Uygulama, test ve geçici profil denemeleri için 15 dakika ayrıldı.

**Hesap ve kayıt.** [Haftalık form](desktop.md#haftada-günlük-sodyum-sınırları) yedi tarih için ayrı beyan ve tüm hafta için kapsam onayı alır. [Python](../app/services/desktop_menu.py) açık v3 vaka sürümünü ve tüm tarihleri doğrular. Etkin besin sınırları ve sıralama hedefleri eşitse aynı arama sonucunu kullanır. [Haftalık seçim](../app/services/desktop_week.py) her günün kesin besin miktarını o günün dış katkısıyla toplar ve özgün işaretle denetler. Yenileme, satın alma hesabı, editöre uygulama ve kayıtta önceki seçim yeniden doğrulanır. SQL şeması değişmedi. Arşiv ve alışveriş listesi dış tuzu içermez.

**M02, M05, M11, M13 ve M15.** [Python testlerinde](../tests/test_desktop_menu.py) tek bir tarihte eşitliği reddeden sınır haftayı durdurdu. Kapalı sınır aynı günü kabul etti. Eksik sodyum, kilitli satır, değişen vaka sürümü ve seçili olmayan bir günün beyanı ayrıca sınandı. [Edge testleri](../desktop/tests/menuGenerator.spec.ts) kısmen doldurulmuş günü korumayı, tarih ve onay değişimini, yedi günlük tabloyu, yenileme karşılaştırmasını ve geri almayı kapsar.

**Bağımsız tam sayım.** 341226 başlangıç değeriyle oluşturulan 48 kurgusal haftada her gün bir satır ve sekiz farklı 100 g seçeneği kullanıldı. Sodyum katkıları 0–70 mg arasında 10 mg aralıklı, tekrar sınırı bir gündü. Haftada 40.320 diziliş denetlendi. Çözümü olan 31 haftanın tamamı üretildi. Üçünde dış katkı tek başına bir günün koşulunu ihlal etti. Kalan 14 haftada ayrı ayrı günler mümkün olsa da yedi farklı içerik birlikte seçilemedi. Kurulan haftalarda bir gün sabitlenince 19 haftada kalan altı gün yenilendi. Diğer 12 haftada çözüm yoktu ve ilk seçim korundu. Sunulan dizilişler tam sayımla eşleşti.

**Geçici profil denemesi.** 900 piksel genişliğinde Edge ve Python birlikte sınandı. İlk altı gün için kurgusal < 1.300 mg sınırı ve 1,25 g plan dışı tuz girildi. 7 Ocak 2027 için 1,5 g dış tuz ve < 1.000 mg sınırıyla aday kalmadı. Son günün sınırı < 1.400 mg seçilince hafta kuruldu. Son günü yenilemek toplamı 1.352 mg'dan 1.399,25 mg'a taşıdı. Diğer altı gün korundu. İki haftanın 14 toplamı ham katalog satırlarından kesirlerle kontrol edildi. Yenilemeyi geri alma ve yineleme, yedi günü kaydedip yeniden okuma, seçilen günü editöre uygulama ve 11 satırı geri alıp yineleme denendi.

**Çalışma kaydı.** 16.44–16.52 TSİ arasında ayrılan 15 dakikanın yaklaşık 8 dakikası kullanıldı. 1.512 Python testi, 60 ek kurulum, yedekleme ve v3 testi, 53 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. [Kapsam ve kaynak](menu-sodium.md#s34--yedi-günlük-kurgusal-deneme) değişmedi. Kurulu paket ve bağımsız klinik doğrulama açık.

### 31 Aralık 2026 · S35 Tip 2 eğitim örneğinde toplam KH dağılımı

**Plan.** İkinci profil için A0 kaynak ve kapsam incelemesini, bağımsız örnekleri ve tek günlük editör denemesini hazırla. Kullanıcının tarihli, kaynaklı günlük toplam KH hedefini mevcut öğün sınırlarıyla denetle. M02, M03, M05, M10, M11 ve M13 için eksik veri, birim, kilit, vaka değişimi, onay ve geri alma davranışlarını sına. Kaynak incelemesi, uygulama ve denemelere 15 dakika ayrıldı. A4 dış uzman incelemesi ve A5 profil birleşimi açık kalır.

**Hesap ve kayıt.** [Kaynak ve örnekler](menu-carbs.md) gram cinsinden toplam KH ile sınırlı. [Editör](desktop.md#tip-2-eğitim-örneğinde-toplam-kh-dağılımı) ortak günlük hedef ve öğün sınırlarını kullanır. [Python](../app/services/menu_carbs.py) açık vaka sürümünü, yaşı, tarihi, öğün sırasını, saatleri, kaynağı ve onayı denetler. Her öğünün doğrulanmış katkısını bir kez sayar. Payı adayın gerçek gün toplamından kesirle hesaplar. Yüzde gösterimi sıralamayı ve elemeyi etkilemez. Veri tabanı şeması değişmedi. Hedef ve kaynak kaydedilmez.

**M02, M03, M05, M10, M11 ve M13.** [64 kurgusal birleşimde](../tests/test_menu_carbs.py) eksik, sıfır ve kesirli katkılar denetlendi. [Servis testlerinde](../tests/test_desktop_menu.py) birim, sınırın iki yanı, kilit, tarif katkısı, değişen hedef, kaynak ve vaka sürümü sınandı. [Edge](../desktop/tests/menuGenerator.spec.ts) iki yerden düzenlenen sınırları, yeni onay gereksinimini, tarih değişimini, alternatif seçimini ve geri almayı kapsar. S35 denemesinde ayrı plan kaydı yapılmadı.

**Bağımsız tam sayım.** Geçici SR Legacy kataloğunda üç öğün ve gün toplamı için 36 senaryo çalıştırıldı. Her biri için farklı miktarların en küçüğü, ortadaki ve en büyüğü seçildi. Her eşik tam değerinde ve iki yanında 0,0001 g farkla sınandı. Her senaryoda 1.536 birleşim doğrudan katalog miktarlarından hesaplandı. Toplam 55.296 karşılaştırmada ihlal ve farklı içerik sayıları eşleşti. Çözülebilen 29 örneğin tamamında aday bulundu. Yedi çözümsüz örnekte aday dönmedi. Sunulan 85 adayın gram sınırları ve öğün yüzdeleri bağımsız hesapla eşleşti.

**Geçici profil denemesi.** 900 piksel genişliğinde Edge ile Python birlikte çalıştırıldı. Kurgusal günlük 160–250 g ve öğünler için sırayla 0–75, 30–100, 50–110 g aralıkları denendi. 1.536 birleşimin 792'si elendi. Kalan 12 farklı içerikten üçü sunuldu. İkinci adayda 48,4936 + 98,99 + 62,97 = 210,4536 g toplam KH bulundu. Uygulanan 11 satır geri alınıp yinelendi. Geçici katalog ve danışan dosyaları bayt düzeyinde değişmedi.

**Çalışma kaydı.** 17.11–17.21 TSİ arasında ayrılan 15 dakikanın yaklaşık 10 dakikası kullanıldı. 1.520 Python testi, 60 ek kurulum, yedekleme ve v3 testi, 55 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Kurulu paket, bağımsız klinik inceleme ve profil birleşimi açık.

### 31 Aralık 2026 · S36 haftalık toplam KH ve tarihli öğün sınırları

**Plan.** [Kurgusal haftada](menu-carbs.md#s36--yedi-günlük-kurgusal-deneme) her tarih için günlük hedef, öğün sınırı, kaynak ve gerçekleşen payları denetle. M02, M05, M11, M13 ve M15 kapsamında eksik veri, kilit, değişiklik, yenileme ve kayıt işlemlerini sına. Uygulama ve denemelere 15 dakika ayrıldı. Sodyum ile birleştirme ve klinik onay kapsam dışı.

**Hesap ve kayıt.** [Python](../app/services/menu_carbs.py) her tarihin hedefini, öğün sırasını, kaynağını ve onayını kontrol eder. Ortak ve tarihli öğün sınırlarından daha yüksek alt sınırı ve daha düşük üst sınırı seçer. Kesişim boşsa aramadan önce tarihi ve öğünü bildirir. Aynı hedef ve kurallarla oluşturulan adaylar yeniden kullanılabilir. Her öğünün payı o günün toplamından hesaplanır. [Editör](desktop.md#haftalık-kh-dağılımı-ve-tarihli-öğün-sınırları) yedi günü öğün bazında karşılaştırır. Şema değişmedi. Haftanın yedi planı mevcut işlemle saklanır. Yalnız günlük karşılaştırma hedefleri arşivde kalır.

**M02, M05, M11, M13 ve M15.** [Servis testlerinde](../tests/test_desktop_menu.py) tek bir tarihte eksik katkı, kilit, tarihli hedefle çelişen sınır, değişen kaynak ve vaka sürümü sınandı. [Edge](../desktop/tests/menuGenerator.spec.ts) tarih seçimi, onay, başarısız gün, öğün karşılaştırması, yenileme, geri alma, kaydetme ve uygulamayı kapsar. H1 örneğinde 9,9999 ve 15,0001 g elendi, 10 ve 15 g kabul edildi.

**Bağımsız tam sayım.** 361226 başlangıç değeriyle 60 kurgusal hafta üretildi. İlk öğünde 10–80 g toplam KH içeren sekiz farklı 100 g seçenek, ikinci öğünde sabit 30 g toplam KH ve ilk öğünde bir tekrar sınırı kullanıldı. Hafta başına 40.320 diziliş incelendi. Çözümü olan 37 haftanın tamamı kuruldu. 12 haftada bir gün için aday yoktu. 11 haftada günler ayrı ayrı mümkünken yedi farklı içerik bir araya gelemedi. Bir gün sabitlendiğinde 19 haftada diğer altı gün yenilendi. Kalan 18 haftada tüm serbest günleri değiştiren diziliş yoktu ve önceki seçim korundu. Sunulan dizilişler ve öğün payları bağımsız hesapla eşleşti.

**Geçici profil denemesi.** 900 piksel genişlikte Edge ile gerçek Python servisi birlikte çalıştırıldı. 1–7 Ocak 2027 için günlük 150–300 g, son gün 160–250 g ve ortak öğün üst sınırı 120 g seçildi. Son gün kahvaltı üst sınırı 1 g iken o tarihte aday kalmadı. 62 g ile hafta oluştu. Son gün yenilenince günlük miktar 210,4536 g'dan 169,9586 g'a, kahvaltı payı yaklaşık %23,04'ten %28,69'a değişti. İki haftanın tüm öğünleri ham katalog değerlerinden kesirlerle doğrulandı. Yenileme geri alınıp yinelendi. Yedi günlük kayıt yeniden okundu ve son günü editöre aktardıktan sonra 11 satır geri alınıp yinelendi.

**Çalışma kaydı.** 17.22–17.30 TSİ arasında ayrılan 15 dakikanın yaklaşık 8 dakikası kullanıldı. 1.525 Python testi, 60 ek kurulum, yedekleme ve v3 testi, 57 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Kurulu paket ve bağımsız klinik inceleme açık.

### 1 Ocak 2027 · S37 Aynı adayda sodyum ve toplam KH

**Plan.** 02.03 TSİ itibarıyla uygulama ve sınamalar için 15 dakika ayrıldı. S33–36 denemelerindeki kullanıcı sınırlarını açık seçimle aynı gün ve haftada sına. M02, M04, M05, M11, M13 ve M15 kapsamında iki ayrı kaynağı, onayları, birlikte karşılanamayan sınırları, yenilemeyi ve arşivi kontrol et. [Sodyum](menu-sodium.md) ve [toplam KH](menu-carbs.md) için mevcut kapsam koşullarının tamamı geçerli. Bu aritmetik deneme A4 ve A5 için bağımsız klinik incelemenin yerini tutmaz.

| Kurgusal örnek | Uygulama öncesi beklenti |
|---|---|
| B1 · 0, 10 ve 30 g toplam KH, besinlerden 1500 mg sodyum, 1,25 g dış tuz | Günlük 35–45 g ile paylar %0, %25, %75. Toplam 2000 mg için ≤ 2000 geçer, < 2000 elenir. |
| B2 · Bir seçenek yalnız KH sınırını, diğeri yalnız sodyum sınırını karşılıyor | Aynı aday iki koşulu sağlamadığı için sonuç boş kalır. İki kaynak ve ilgili sınırlar birlikte gösterilir. |
| B3 · Bir beyanın tarihi, kapsamı veya onayı eksik | Katalog açılmadan işlem durur. Birleşim seçilmeden iki beyan gönderilemez. |
| B4 · Son günün ek KH sınırıyla sodyum sınırı birlikte karşılanamıyor | Son tarih bildirilir. Kısmi hafta, alışveriş listesi veya kayıt oluşmaz. |

**M02, M04, M05, M11, M13 ve M15.** [Python servisi](../app/services/desktop_menu.py) kayıtlı vaka sürümünü ve yaşı tek okumada alır. Her tarihte iki beyanı ayrı ayrı doğrular. Sodyum için plan dışı katkıyı düştükten sonra kalan miktarı aynı adayın günlük ve öğünlük KH kurallarıyla birlikte aramaya ekler. Seçilen adayın kesin katkılarıyla özgün sodyum sınırını ve KH paylarını tekrar hesaplar. B2 ve B4 sonlu seçenekler içindeki uyuşmazlığı gösterir. Farklı birimlerdeki sayılar doğrudan karşılaştırılmaz. [Servis testleri](../tests/test_desktop_menu.py) ve [editör testleri](../desktop/tests/menuGenerator.spec.ts) onay, sınır, kaynak, yenileme ve kayıt davranışlarını kapsar. SQLite şeması değişmedi.

**Bağımsız tam sayım.** 370127 başlangıç değeriyle 48 haftanın her biri için 40.320 diziliş denetlendi. İlk öğünde sekiz ayrı 100 g seçenekte sırasıyla 10–80 g toplam KH (10 g adımla) ve 70, 20, 50, 0, 30, 10, 60, 40 mg sodyum vardı. İkinci öğün 30 g KH ve 50 mg sodyumla sabitti. Dış katkı gün sırasıyla 0–600 mg arasında 100 mg arttı. Günlere farklı KH aralıkları ve açık veya kapalı sodyum üst sınırları verildi. İlk öğünde her içerik en çok bir gün seçilebildi. Çözümü olan 33 haftanın tümü kuruldu. 11 haftada bir gün için aday kalmadı. Dört haftada yedi farklı içerik bir araya gelemedi. İlk gün sabitlenince 20 haftada kalan altı gün yenilendi, diğer 13 haftada önceki seçim korundu. Seçimler, toplamlar ve paylar ayrı hesapla eşleşti.

**Geçici profil denemesi.** 900 piksel genişliğinde Edge, Python servisi ve geçici SR Legacy kataloğuyla 1–7 Ocak 2027 haftası denendi. Kurgusal sınırlar günlük 160–250 g toplam KH, her öğünde en çok 120 g KH, 1,25 g dış tuz ve günlük < 1300 mg sodyumdu. Ham katalog satırlarından kesirlerle hesaplanan 1536 birleşimin 901'i ve 12 farklı içerik koşulları karşıladı. İlk haftanın ve son günü yenilenmiş haftanın 14 günlük sonucu bağımsız hesapla eşleşti. Yenileme geri alınıp yinelendi. Hafta kaydedildi, seçilen gün editöre aktarıldı ve 11 satır geri alınıp yinelendi. [Kullanım ve arşiv kapsamı](desktop.md#sodyum-ve-toplam-kh-sınırlarını-birlikte-deneme).

Tek günlük denemede aynı hedeflerle sodyum üst sınırı < 501 mg seçilince dış katkıdan sonra besinler için < 1 mg kaldı. Tüm birleşimler elendi. Sınır < 1300 mg yapılıp onaylar yenilenince üç alternatif sunuldu. İkinci alternatif editöre aktarıldı, geri alındı ve yinelendi.

**Çalışma kaydı.** 02.03–02.16 TSİ arasında ayrılan 15 dakikanın yaklaşık 13 dakikası kullanıldı. 1528 Python testi, 60 ek kurulum, yedekleme ve v3 testi, 59 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Kurulu paket, kaynak beyanlarının doğruluğu ve bağımsız klinik değerlendirme açık.

### 1 Ocak 2027 · S38 Birleşik aramada eleme nedenleri

**Plan.** 02.17 TSİ itibarıyla uygulama ve denemelere 15 dakika ayrıldı. M01, M02, M04, M09 ve M15 kapsamında birden çok sınırı ihlal eden aynı birleşimi özette yalnız bir kez say. Günlük ve haftalık sonuçları karşılaştır. Öğün sınırlarında da son öğün dizinini kullan ve tam taramayla eşleşmeyi sına.

| Kurgusal örnek | Uygulama öncesi beklenti |
|---|---|
| C1 · Bir birleşim günlük ve öğünlük KH sınırlarını aynı anda ihlal ediyor | İki kural sayacı artar. Özetin yalnız KH grubuna bir birleşim eklenir. |
| C2 · Sodyum ve KH sınırlarının ikisi de ihlal ediliyor | İki sınırın birlikte ihlal edildiği gruba bir kez eklenir. Başka zorunlu sınır da ihlal edilirse diğer sınırlar grubuna ayrılır. |
| C3 · Zorunlu veri eksik veya arama iptal edildi | Eksik birleşim sınır ihlali sayılmaz. Yarıda kesilen aramadan özet dönmez. |
| C4 · Son günün sayıları önceki altı günden farklı | Özet seçilen tarihe aittir. Aday kalmazsa ilk başarısız tarihin sayıları gösterilir. |

**Hesap.** [Arama motoru](../app/engine/menu_search.py) eksiksiz bir birleşimde ihlal edilen öge kodlarını bir kez sayar. İlk öğünlerdeki ihlal o öğün dizisiyle kurulabilecek tüm son öğün seçenekleri için geçerlidir. Son öğün sınırı doğrudan öğün miktarını, günlük sınır ise önceki toplamla son öğünün toplamını karşılaştırır. Miktarların toplanma sırası korunur. Birden fazla öge için elenen seçenekler kesişimlerine göre ayrılır. Grup sayıları toplamı elenen birleşim sayısıyla uyuşmazsa sonuç verilmez. Eksik veri, karışık öge tanımları veya son öğünde 2–512 aralığı dışında seçenek sayısı varsa tam tarama yapılır.

**M01, M02, M04 ve M09.** [Motor testleri](../tests/test_menu_search.py) dört karşılaştırma işaretini, öğün konumlarını, eşitlikleri, eksik veriyi ve çakışan üç ögeyi kapsar. 380127 başlangıç değeriyle yapılan ek denemede 128 kurgusal örnekte her biri dört seçenekli üç öğün kullanıldı. 8192 birleşimin 592'si geçti, 7088'i elendi ve 512'sinde veri eksikti. Dizinli arama, tam tarama ve ayrı tam sayı hesabında aday sırası, ihlal grupları ve kural sayıları eşleşti. Tüm seçeneklerin elendiği bir arama sırasında iptal sinyali verildi. Kısmi sonuç dönmedi.

**M15.** [Editörde](desktop.md#eleme-nedenleri) 900 piksel genişlikte Edge ile Python servisi ve geçici SR Legacy kataloğu birlikte sınandı. S37 örneğindeki son günün sodyum sınırı < 1250 mg olarak değiştirildi. Yedi satır da ham katalog miktarlarından yapılan kesir hesabıyla eşleşti. Son gün yenilendi, geri alındı, yinelendi ve hafta kaydedildi. Seçilen gün editöre aktarıldı. Arşiv ve SQLite şeması değişmedi.

| Tarihler | Geçen | Yalnız sodyum | Yalnız KH | İkisi de | Diğer | Eksik |
|---|---:|---:|---:|---:|---:|---:|
| 1–6 Ocak 2027, her gün | 901 | 35 | 566 | 34 | 0 | 0 |
| 7 Ocak 2027 | 821 | 115 | 501 | 99 | 0 | 0 |

**Arama süresi.** Windows ve Python 3.13.16 ile aynı 1536 birleşimde her yöntem bir kez ısıtıldı. Ardından yöntemlerin sırası dönüşümlü olarak değiştirilerek beşer ölçüm yapıldı. Tablodaki süreler yalnız Python `search` çağrısının ortancasıdır. Katalog okuma, bağımsız son kontrol, haftanın kurulması ve arayüz dahil değildir. Ayrı testler de çalışıyordu. Bu ölçümler kurulu paket performansını göstermez.

| Kurgusal günlük sodyum sınırı | Geçen | Tam tarama | Dizinli arama |
|---|---:|---:|---:|
| < 1300 mg | 901 | 187,77 ms | 123,11 ms |
| < 1150 mg | 452 | 191,33 ms | 71,18 ms |
| < 501 mg | 0 | 203,27 ms | 14,96 ms |

**Çalışma kaydı.** 02.17–02.24 TSİ arasında ayrılan 15 dakikanın yaklaşık 7 dakikası kullanıldı. 1535 Python testi, 60 ek kurulum, yedekleme ve v3 testi, 60 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Yeni klinik eşik eklenmedi. Sınamalar arama, sayım ve gösterimle sınırlı. Kurulu paket ve bağımsız klinik değerlendirme açık.

### 1 Ocak 2027 · S39 Aday çıkmadığında tek sınır ihlalleri

**Plan.** 02.25 TSİ itibarıyla geliştirme ve testlere 15 dakika ayrıldı. M01, M02, M04, M05 ve M15 kapsamında, diğer tüm zorunlu sınırları karşılayıp yalnız bir sınırda elenen birleşimleri say. Her sınır için bu grupta gözlenen en yakın miktarı göster. Arama koşullarını ve taslağı değiştirme.

| Kurgusal örnek | Uygulama öncesi beklenti |
|---|---|
| D1 · 60–61 kcal istenen öğünde 57 ve 85,5 kcal var | Alt sınır için 57, üst sınır için 85,5 kcal görünür. |
| D2 · Hem gün hem öğün KH sınırı ihlal ediliyor | Tek öge ihlal edilmiş olsa da iki sınır ihlali var. Bu birleşim tek sınır tablosunda yer almaz. |
| D3 · Besinlerden 1500 mg sodyum ve 500 mg dış katkı, günlük sınır < 2000 mg | Besin sınırı < 1500 mg olduğu için eşitlik elenir. Dış katkı tekrar sayılmaz. |
| D4 · Eksik katkı, dışlanmış seçenek veya başarılı gün | Bu sonuçlardan tek sınır ihlali açıklaması üretilmez. Başarısız haftada yalnız ilk başarısız gün incelenir. |

**Hesap.** [Python motoru](../app/engine/menu_search.py) aynı birleşimde ihlal edilen özgün sınırları ögeye göre gruplamadan önce karşılaştırır. Tek bir sınırı ihlal edenler arasında alt sınır için en yüksek, üst sınır için en düşük miktarı tutar. Gün ve öğün sınırları ayrıdır. Dizinli arama aynı son öğün konumunu birden fazla sınır eliyorsa o konumu tekli sayımdan çıkarır. Tam tarama aynı işlemi her birleşim için ayrı yapar. [Editördeki tablo](desktop.md#tek-sınırda-elenen-birleşimler) yalnız miktar ve sayı gösterir. Hedef önerisi üretilmez. Şema ve arşiv değişmedi.

**Bağımsız sayım.** 390127 başlangıç değeriyle üretilen 256 örnekte üç öğünün her birinde dört seçenek kullanıldı. 16384 birleşimin 1033'ü geçti, 1024'ünde veri eksikti. 2659 birleşim bir, 11668 birleşim en az iki sınırı ihlal etti. Ayrı tam sayı hesabında sınıra mutlak uzaklığı en küçük değer seçildi. Tek sınır sayıları, en yakın miktarlar ve aday sıraları iki arama yöntemiyle eşleşti.

**Geçici profil denemesi.** 900 piksel genişliğinde Edge ve gerçek Python servisiyle SR Legacy kataloğunun ilk üç öğünü kullanıldı. Kurgusal günlük 180–220 g KH aralığı, öğünler için sırasıyla 55, 95 ve 90 g üst sınır, 1,25 g dış tuz ve < 1007,3 mg günlük sodyum sınırı girildi. 1536 birleşimin 1178'i en az iki sınırı ihlal etti. Tek sınırda elenen 358 birleşimin dağılımı ve en yakın miktarları ham katalog satırlarından yapılan kesir hesabıyla eşleşti.

| Kapsam ve sınır | En yakın miktar | Birleşim |
|---|---:|---:|
| Akşam KH ≤ 90 g | 104,1 g | 4 |
| Günlük KH ≥ 180 g | 173,2264 g | 2 |
| Besinlerden sodyum < 507,3 mg | 507,3 mg | 352 |

Günlük aramada yalnız sodyum işareti ≤ olarak değiştirilip onaylar yenilendiğinde bir aday bulundu. Editöre uygulanan 11 satır geri alındı ve yinelendi. Haftada ilk altı gün için < 1300 mg, 7 Ocak için < 1007,3 mg girildi. Son günün tablosu aynı değerleri verdi. Kısmi hafta ve alışveriş listesi oluşmadı. Geçici katalog ile danışan dosyalarının baytları değişmedi.

**Çalışma kaydı.** 02.25–02.31 TSİ arasında ayrılan 15 dakikanın yaklaşık 6 dakikası kullanıldı. 1541 Python testi, 60 ek kurulum, yedekleme ve v3 testi, 61 Edge testi ve bir Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Kontroller kurgusal arama, hesap ve gösterimle sınırlı. Kurulu paket ve bağımsız klinik doğrulama açık.

### 1 Ocak 2027 · S40 Eksik verinin kaynağını bulma

**Plan.** 02.33 TSİ itibarıyla uygulama ve denemelere 15 dakika ayrıldı. M02, M05, M06, M07, M11 ve M15 kapsamında günlük ve haftalık aramalarda eksik ögeyi, öğünü, satırı ve varsa tarifin eksik malzemesini göster. Aynı kaynağın gram seçeneklerini birleştir. Mevcut dışlama, kilit, onay ve arşiv kurallarını koru.

| Kurgusal örnek | Uygulama öncesi beklenti |
|---|---|
| E1 · Aynı besinin iki gramajında enerji ve yağ bilinmiyor, protein sıfır | Aynı öğün ve satır için tek kaynak gösterilir. Yalnız enerji ve yağ eksik sayılır. |
| E2 · Tarifin iki malzemesinde farklı ögeler eksik | Her öge için tarif sürümü, doğru malzeme sırası ve FDC kimliği görünür. |
| E3 · Bir seçenek dışlanır, diğer seçeneklerin bir kısmında eksik veri vardır | Dışlama sonrası taranan birleşimler sayılır. Birleşim birden fazla kaynaktan etkilenebilir. |
| E4 · Değiştirilecek satırdan sonra kilitli bir satırda veri eksik | Hata, editördeki özgün satır konumunu gösterir. |

**Uygulama.** Python, aramada kullanılan besin ve tarifleri bellekte inceler. Öge tutarı sıfırsa katkı bilinir. Tutar yoksa veya tarifte kısmi toplam varsa eksik katkı bildirilir. Malzeme konumu ancak kapsamın boyutu tarif girdileriyle uyuşuyorsa gösterilir. Kilitli satırdaki hata ilk eksik katkıyı belirtir. Yeni SQL sorgusu, şema veya arşiv alanı eklenmedi.

Her satır için kaynağın geçtiği öğün seçeneği sayısı, diğer öğünlerde kalan seçenek sayılarının çarpımıyla çarpılır. Dışlanan seçenekler iki sayıya da girmez. Bir satırda birden fazla öge eksik olsa da satır bir kez sayılır. Farklı satırların etkileri örtüşebildiğinden toplamı arama motoru verir. Başarılı haftada öğün seçenekleri ve verisi gereken ögeler yedi gün ortaktır. Hedef miktarları günlere göre değişebilir.

**Edge ve Python denemeleri.** 900 piksel genişlikte, geçici USDA kopyalarında ve kurgusal vakalarda aşağıdaki sonuçlar gözlendi.

| Deneme | Sonuç |
|---|---|
| Kahvaltıda domatesin enerjisi, öğle ve akşam nohutun yağı bilinmiyor | 1536 birleşimin 1280'i eksik. Satır sayıları sırasıyla 768, 768 ve 512. İki farklı içerik kaldı. İkinci adayın 11 satırı uygulandı, geri alındı ve yinelendi. |
| Mercimek çorbası 0,5–1,5 porsiyon, adım 0,5 | 576 birleşim elendi. Tarif 1 v1 için enerji ilk malzemeye (FDC 172420), yağ ikinci malzemeye (FDC 170000) bağlandı. Uygulama düğmesi gösterilmedi. |
| Haftada akşam alabalığının proteini bilinmiyor | Gün başına 512 birleşim elendi. Sekiz farklı içerikten yedi gün seçildi. FDC 173718 alışverişe girmedi. 7 Ocak yenilenemediğinde hafta ve kaynak bilgisi korundu. Gün editöre uygulandı, geri alındı ve yinelendi. |

**Çalışma kaydı.** 02.33–02.41 TSİ arasında ayrılan 15 dakikanın yaklaşık 8 dakikası kullanıldı. Python 3.13.16 ile 1544 ana test ve 60 ek test, Edge ile 62 test ve Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Geçici SQLite dosyalarının deneme öncesi ve sonrasındaki içerikleri aynı kaldı. Doğrulama, kurgusal girdilerin hesaplanması ve gösterimiyle sınırlı. Kurulu paket ve bağımsız klinik doğrulama açık.

### 1 Ocak 2027 · S41 Öğün seçenekleri ve içerik çeşitliliği

**Plan.** 02.45 TSİ itibarıyla 15 dakika ayrıldı. A4 için bağımsız inceleme açık. M01, M02, M05, M06, M09, M12 ve M15 kapsamında, üçten az farklı günlük menü kaldığında bunun nedenini açıklamaya yardımcı olacak öğün sayılarını göster. Her öğündeki tam seçenekleri dışlama, eksik katkı, öğün sınırı, uygun güne girememe ve uygun güne katılma sırasıyla ayır. İçerik sayısını ilk üç adayla sınırlama.

| Kurgusal örnek | Uygulama öncesi beklenti |
|---|---|
| Ç1 · Üç öğünün her birinde 1, 2, 3 ve 6 birimlik dört seçenek, günlük toplam tam 6 | Her öğünün üç seçeneği en az bir uygun güne girer. Altı birimlik seçenek hiçbirine giremez. |
| Ç2 · Aynı örnekte 3 ve 6 birimlik seçeneklerin katkısı bilinmiyor, ilk öğün en az 2 birim | İlk öğünde iki eksik, bir öğün sınırı ihlali ve bir kullanılabilir seçenek olur. Diğer iki öğünde birer seçenek yalnız gün birleştirilirken elenir. |
| Ç3 · Aynı tarifin ve besinin üçer miktarı | Dokuz geçerli öğün seçeneği tek içerik ve tek günlük alternatif verir. |
| Ç4 · Bir öğünün bütün seçenekleri dışlanır | Arama yapılmadığı belirtilir. Kalan öğünler için ihlal veya uygunluk sonucu üretilmez. |

**Uygulama.** Python, her öğünde uygun günlere katılan seçenekleri bir kez sayar. Diğer seçenekleri eksik katkı, öğün sınırı ve eşleşememe sırasıyla ayırır. Servis, aynı seçeneği eleyen birden çok dışlamayı tek kez sayar. Farklı içerikleri bağımsız kesir denetiminden geçmiş tüm günlük menülerden çıkarır. İlk üç aday sınırı bundan sonra uygulanır. Hesap bellekte yapılır. Yeni SQL sorgusu, şema veya arşiv alanı gerekmez.

[Masaüstü tablosu](desktop.md#öğün-seçenekleri-ve-içerik-çeşitliliği) üçten az farklı günlük menü kaldığında açılır. Haftada gün değiştikçe o tarihin arama sonuçlarını gösterir. Sayılar haftalık tekrar koşullarından önceki günlük aramaya aittir.

**Edge ve Python denemesi.** 900 piksel genişlikte kurgusal bir gün ve geçici USDA kataloğu kullanıldı. Edge'de görüntülenen tüm hücreler Python yanıtıyla karşılaştırıldı.

| Deneme | Gözlenen sonuç |
|---|---|
| Örnek hedefler, zorunlu sınır yok | 1536 birleşimde 12 günlük içerik kaldı. Kahvaltıda 8 seçenek ve 2 içerik, öğlede 8 seçenek ve 2 içerik, akşamda 24 seçenek ve 3 içerik vardı. |
| Enerji tam 1746,82 kcal | Tek günlük içerik kaldı. Kahvaltıda 7, öğlede 7 ve akşamda 23 seçenek eşleşmedi. Her öğünde bir seçenek uygun bulundu. |
| 1–7 Ocak haftası, ortak hedefler | Gün başına 12 içerik bulundu. 7 Ocak seçilince tablo tarihi değişti. |
| Kahvaltıda FDC 173424 dışlandı | Kahvaltının 8 seçeneği de elendi. Arama başlamadı. Öğle ve akşam için yalnız toplam ve dışlama sayıları gösterildi. |

Deneme öncesinde ve sonrasında geçici SQLite dosyasının içeriği aynıydı. Bu deneme yazılımın sayımını ve gösterimini kapsar. Kurulu paket ve bağımsız klinik doğrulama kapsam dışındadır.

### 1 Ocak 2027 · S42 Günlük alternatiflerde çeşitlilik

**Plan.** 04.24 TSİ itibarıyla uygulama ve denemeler için 15 dakika ayrıldı. M01, M02, M05, M06, M11, M12 ve M13 kapsamında tek günlük masaüstü aramasında aynı kaynakların gereksiz tekrarını azalt ve alternatifler arasındaki içerik farklarını göster. Zorunlu kurallar, hedef sırası, tercihler, onay ve haftalık seçim korunacak. A4 için dış uzman incelemesi açık.

| Kurgusal örnek | Uygulama öncesi beklenti |
|---|---|
| İki öğünde A ve B seçenekleri, hedefler eşit | AA yerine AB, ardından BA seçilir. Üçüncü sırada eşitlik kimlik sırasıyla çözülür. |
| İlk öğünde A veya B, ikinci öğünde C veya D, tüm hedefler eşit | AC'den sonra iki öğünü de değişen BD gelir. |
| A iki öğünde de kullanıldığında hedefe daha yakın | Hedef önceliği korunur. AA ilk sırada kalır. |
| Aynı tarifin farklı porsiyonları ve kilitli bir öğün | Gramaj farkı yeni içerik sayılmaz. Kilit korunur ve seçim yeniden denetlenir. |

**Uygulama.** [Günlük masaüstü önizlemesi](desktop.md#günlük-alternatifleri-karşılaştırma) her içerikten en yakın porsiyonu tutar. Python, uygun günleri hedef uzaklıkları ve karşılanan farklı tercih sayısından sonra öğünler arası tekrar sayısına göre sıralar. Bir kaynağın geçtiği farklı öğün sayısından bir çıkarılır ve bu sayılar toplanır. Besin için FDC, tarif için tarif kimliği kullanılır. Tarif malzemeleri tekrar sayısına katılmaz. Aynı öğündeki satır sırası, bölünmüş porsiyonlar ve gramajlar bu ölçüyü değiştirmez.

İlk üç yer sırayla doldurulur. Yukarıdaki ölçütlerde tam eşitlik varsa aynı öğün konumunda daha önce seçilmeyen içeriklerin sayısı en yüksek aday öne alınır. Son eşitlikte kararlı kimlik sırası korunur. Bu yöntem tüm üçlüleri karşılaştırmaz. Hedefler gevşetilmez ve uygun aday havuzu daraltılmaz. Haftalık seçim kendi tekrar kurallarını kullanır. SQL sorgusu veya arşiv alanı eklenmedi.

**Kurgusal deneme.** 900 piksel genişlikte Edge ile geçici USDA kataloğuna bağlı Python servisi kullanıldı. Örnek hedeflerde ilk üç adayın enerjisi önceki sırayla 1746,82, 1745,82 ve 1743,82 kcal olarak kaldı. Dört hedefi de tüm adayların eşit uzaklıkta kalacağı kadar genişletince 1536 birleşimden 12 farklı içerik bulundu.

| Alternatif | Kahvaltıdaki sebze | Öğle ana bileşeni | Akşam ana bileşeni | Öğünler arası tekrar |
|---|---|---|---|---|
| 1 | Salatalık | Tavuk | Alabalık | 0 |
| 2 | Domates | Nohut | Tavuk | 0 |
| 3 | Salatalık | Tavuk | Nohut | 0 |

Ekrandaki farklar birinci adayla satır satır karşılaştırıldı. İkinci adayda üç öğün, üçüncü adayda yalnız akşam değişti. Üçüncü adayın 11 satırı editöre uygulandı, geri alındı ve yinelendi. Geçici katalog dosyasının içeriği değişmedi. [A4 için aritmetik denetim ve açık işler](menu-sodium.md#a4-bağımsız-inceleme-durumu) ayrı kaydedildi.

**Çalışma kaydı.** 04.24–04.34 TSİ arasında ayrılan 15 dakikanın yaklaşık 10 dakikası kullanıldı. Ayrı bir tam taramada 180 kurgusal senaryo ve 2773 günlük birleşim için gösterilen 381 adayın sırası beklentiyle eşleşti. Python 3.13 ile 1554 ana test ve 60 ek test, Edge ile 65 test ve Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Günlük önizlemede M01, M02, M05, M06, M11, M12 ve M13 için yazılım kontrolleri geçti. Kurulu pakette kabul ve bağımsız uzman incelemesi açık.

### 1 Ocak 2027 · S43 Türk mutfağından esinlenen beş öğün şablonu

**Plan.** 04.38 TSİ itibarıyla 10 dakika ayrıldı. A4 için dış uzman incelemesi açık. M01, M02, M06, M11, M12 ve M15 kapsamında mevcut varsayılanları koruyarak beş şablon ekle. Kurgusal kahvaltı, öğle ve akşam seçiminde 8 × 4 × 8 = 256 miktar birleşimi ve 4 × 2 × 2 = 16 farklı içerik bekleniyor. İki ek şablonda 6 × 4 = 24 içerik olmalı. Tahin dışlanırsa tahinli kahvaltı ile arama başlamamalı.

**Uygulama.** [Beş şablon](desktop.md#türk-mutfağından-esinlenen-öğün-şablonları) mevcut grup seçimiyle çalışır. İlk satır, haftalık ana öğün kontrolünde kullanılacağı için bulgur salatasında bakliyat, balık ve rokada balıktır. Arama sırasında tarif veya besin kaydı oluşturulmaz. Malzemeler ve net gramlar editörde ayrı satırlardır. SQL ve şema değişmedi.

**Kurgusal örnek.** Tahinli kahvaltı, bulgur salatası ve balık ve roka birlikte 256 birleşim ve 16 farklı içerik verdi. Beş şablondaki 27 farklı FDC kaydının tamamında enerji, protein, toplam KH, yağ ve sodyum alanları doluydu. USDA SR Legacy 2018-04 arşivindeki miktarlar kesirlerle bağımsız olarak toplandı. Örnek hedeflerle, zorunlu aralık olmadan ilk üç adayın 12 toplamı da eşleşti.

| Alternatif | Enerji (kcal) | Protein (g) | Toplam KH (g) | Yağ (g) |
|---|---:|---:|---:|---:|
| 1 | 1534,68 | 80,116 | 180,4074 | 59,804 |
| 2 | 1527,18 | 81,651 | 183,3974 | 56,869 |
| 3 | 1505,58 | 79,171 | 173,6064 | 59,525 |

**Edge denemesi.** 900 piksel genişlikte, 1–7 Ocak haftasında balıklar art arda tekrarlanmadı. Meyve ve kuruyemiş, yoğurtlu salata ve balık ve roka seçildiğinde 192 birleşimde 48 farklı içerik kaldı. İkinci alternatifin 12 satırı uygulandı, geri alındı ve yinelendi. Geçici katalog dosyasının içeriği değişmedi.

**Sınırlar.** Tahin dışlanınca sekiz kahvaltı seçeneği de elendi. İki ek şablonda fındığın enerji katkısı geçici kopyada kaldırılınca 24 birleşimin 12'si eksik sayıldı. Bu kontroller yerel ürün eşdeğerliğini, alerjen güvenliğini veya klinik uygunluğu değerlendirmez.

**Çalışma kaydı.** 04.38–04.46 TSİ arasında ayrılan 10 dakikanın yaklaşık 8 dakikası kullanıldı. Python 3.13 ile 1556 ana test ve 60 ek test, Edge ile 65 test ve Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Kurulu paket doğrulaması ve A4 dış uzman incelemesi açık.

### 1 Ocak 2027 · S44 Besin tercihlerini öğünle eşleştirme

**Plan.** 04.52 TSİ itibarıyla uygulama ve doğrulama için 12 dakika ayrıldı. A4 dış uzman incelemesi açık. M01, M05, M06, M11, M12 ve M15 kapsamında günlük ve haftalık aramada tercih edilen her besin için isteğe bağlı bir öğün seçilebilsin. Hedef sırası, kilitler, dışlamalar, haftalık tekrar sınırı ve onaylar korunacak.

| Kurgusal örnek | Uygulama öncesi beklenti |
|---|---|
| İki öğünde A veya B, A ikinci öğünde tercih ediliyor | Hedef uzaklıkları eşitse BA, AA'dan önce gelir. AB'de A ilk öğünde görülür ama tercih karşılanmaz. |
| Aynı öğünde A hem doğrudan hem tarifte var | Tek öğün ve tek tercih sayılır. A başka bir öğünde de varsa ek kullanım görünür. |
| Hedefe en yakın adayda A istenen öğünde yok | Daha yakın aday önde kalır. Tercih aday elemez. |
| Önizlemeden sonra tercihin öğünü değişiyor | Gün veya hafta yeniden onaylanmadan eski sonuç uygulanamaz. |

**Uygulama.** [Öğün tercihi](desktop.md#dışlama-ve-tercihler) her besin için isteğe bağlıdır. Python, FDC ve kaynak çiftini doğrudan satırlarda ve tarif malzemelerinde arar. Birden başlayan öğün sıralarını her besin için tekilleştirir. Öğün belirtildiyse yalnız o öğünde bulunan besine, belirtilmediyse herhangi bir öğünde bulunan besine bir eşleşme verir. Hedef uzaklıkları ve eşleşme sayısı aynıysa öğün belirtilen her besinin ilk kullanımı aşan öğün sayıları toplanır. Toplamı küçük olan aday öne gelir. Günlük aramada S42 sıralaması bundan sonra uygulanır. Hafta oluşturulurken yedi günün ayrı koşulları ve mevcut tekrar sınırları korunur.

Arama ve ekran aynı eşleşme hesabını kullanır. Tercih edilen besin hiçbir seçenekte bulunmuyorsa tercih karşılanmamış görünür. Eşleşme bir eleme kuralı oluşturmaz. Tercihler açık arama ve onay denetimiyle sınırlıdır. SQL, şema ve arşiv değişmez.

**Geçici USDA kataloğu ve Edge denemesi.** 900 piksel genişlikte, dört hedef aralığı tüm menüleri kapsayacak şekilde genişletildi. Başlangıç şablonlarında 1536 birleşim ve 12 farklı günlük içerik korundu. FDC 171477 öğleye seçildiğinde üç adayda da yalnız öğlede yer aldı. Akşama alındığında ilk iki adayda yalnız akşamda, üçüncüde öğle ve akşamda yer aldı.

1–7 Ocak haftasında akşam tercihi dört günde karşılandı. İki günde yalnız öğlede bulundu ve bir günde menüde yer almadı. Yedi tarihin gösterimi seçilen gerçek satırlarla karşılaştırıldı. Tek güne dönünce 11 satır uygulandı, geri alındı ve yinelendi. Geçici katalog dosyası aynı kaldı. Bu deneme yazılımın sıralama ve gösterim davranışını kapsar.

**Çalışma kaydı.** 04.52–05.00 TSİ arasında ayrılan 12 dakikanın yaklaşık 8 dakikası kullanıldı. Ayrı bir tam taramada 240 kurgusal örnek ve 3473 birleşim için gösterilen 515 adayın sırası ve tercih konumları eşleşti. Python 3.13 ile 1560 ana test ve 60 ek test, Edge ile 66 test ve Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Kurulu paket doğrulaması ve A4 dış uzman incelemesi açık.

### 1 Ocak 2027 · S45 Günlük aramada gereksiz toplamları azaltma

**Plan.** 05.05 TSİ itibarıyla 10 dakika ayrıldı. M01, M02, M03 ve M09 kapsamında 14 ve 81 ögeli kurgusal kataloglarda günlük arama maliyetini ölç. Dört ögeyle aramada kullanılmayan sütunlar için her birleşimde yeniden toplam oluşturma. Eşleşme sırası, eksik katkılar, birim uyuşmazlıkları, iptal ve tam aday denetimi korunmalı. A4 dış uzman incelemesi açık.

**Uygulama.** İlk ölçümde 1536 günlük birleşimin aramasında en çok süre öğünleri toplarken geçti. [Arama motoru](../app/engine/menu_search.py) her seçeneği önce tüm ögeleriyle analiz eder. Birleşim sayısı analiz edilen seçenek sayısını aşıyorsa indeksli arama, günlük toplamlar için yalnız kurallarda kullanılan ögeleri tutar. Aynı ögenin adında veya biriminde uyuşmazlık varsa özgün tam hesap yoluna döner. İndekssiz tarama karşılaştırma için korunur. Adayların özgün satırları, kesir denetimi, hedef sıralaması ve editörde sunulan tam hesap değişmez.

**Ölçüm.** Yerel Windows ortamında Python 3.13 ile üç öğün, her seçenekte bir kurgusal besin ve dört bağlayıcı alt sınır kullanıldı. Bütün birleşimler geçerliydi. Aynı girdilerle daraltmayı kapatıp açarak, çalışma sırasını dönüşümlü değiştirerek her yolu beş kez ölçtük. Her çiftin tam arama sonucu eşleşti. Tabloda ortanca süreler yer alıyor.

| Öge | Öğün seçenekleri | Birleşim | Tüm ögeleri toplama | Kural ögelerini toplama |
|---|---|---:|---:|---:|
| 14 | 8 × 8 × 24 | 1536 | 158,3 ms | 76,5 ms |
| 81 | 8 × 8 × 24 | 1536 | 788,4 ms | 91,5 ms |
| 14 | 16 × 16 × 24 | 6144 | 735,0 ms | 299,5 ms |

Bu süreler yalnız Python aramasını kapsar. Katalog okuma, kesir denetimi, sıralama ve ekran çizimi dahil değildir. Ayrı bir geçici USDA denemesinde öğle tercihiyle üç günlük alternatif, yedi günlük plan ve tüm adayların elendiği gün için servis yanıtları iki yolda birebir eşleşti. Katalog dosyası değişmedi.

**Çalışma kaydı.** 05.05–05.11 TSİ arasında ayrılan 10 dakikanın yaklaşık 6 dakikası kullanıldı. Python 3.13 ile 1565 ana test ve 60 ek test, Edge ile 66 test ve Rust bağlantı testi geçti. Windows geliştirme derlemesi tamamlandı. Kurulu pakette uçtan uca süre ölçümü ve bağımsız klinik inceleme açık.

### 2 Ocak 2027 · S46 Hedef önceliği ve S47 aday karşılaştırması

**Plan.** 00.16 TSİ itibarıyla iki adım için toplam 15 dakika ayrıldı. M01, M02, M05 ve M15 kapsamında günlük ve haftalık aramanın dört hedefini kullanıcı sıralayabilsin. Tüm günleri veya alternatifleri kendi hedefleriyle aynı tabloda inceleyebilsin. Hedef tutturma sırası bir klinik öneri değildir. A4 bağımsız incelemesi açık.

| Kurgusal deneme | Önceden belirlenen sonuç |
|---|---|
| Enerjiye ve proteine en yakın iki içerik farklı | İlk hedef değişince ilk aday değişir. Aynı sırayla tekrarlandığında sonuç sabittir. |
| Zorunlu sınır veya kilitli öğün var | Öncelik değişse de kısıtlar ve kilitler korunur. Eksik, tekrarlı veya bilinmeyen hedef kodu reddedilir. |
| Önizlemeden sonra sıra değişir | Eski onayla günlük veya haftalık plan uygulanamaz. |
| Haftada tek güne farklı hedef girilir | Karşılaştırmada o gün kendi hedefini kullanır. Günler arasında ortalama alınmaz. |

**S46 · Arama sırası.** [Masaüstü servisi](../app/services/desktop_menu.py) isteğe bağlı `targetOrder` dizisinde dört ögenin de tam bir kez yer almasını bekler. Alan gönderilmezse enerji, protein, toplam KH, yağ sırasını kullanır. Her tarih için hedefler bu sırada oluşturulur. Kural sırası, zorunlu sınırlar, eksik veri denetimi, kilitler ve haftalık tekrar sınırı değişmez. Sıra değiştiğinde önceki onay geçersizdir. Haftayı kaydederken karşılaştırma hedefleri eski sabit sıraya döner. Aynı içerik ve hedeflerle yalnız arama sırasını değiştirmek ikinci bir arşiv kaydı oluşturmaz. SQL ve şema değişmedi.

**S47 · Karşılaştırma.** [Hedef tablosu](desktop.md#hedef-önceliği-ve-aday-karşılaştırması) her alternatifin veya tarihin kendi günlük toplamını, hedefini ve farkını gösterir. Seçim, ayrıntılarla birlikte güncellenir. Günlük adaylar için [sıralama işlevi](../app/services/menu_preview.py) ile aynı ölçütler kullanılarak ilk adaydan ayrılan ilk ölçüt bulunur. Önce tam kesirlerle hedef uzaklıkları, ardından tercih sayısı, öğün belirtilen tercihlerde ek kullanım ve öğünler arası tekrar karşılaştırılır. Tümü eşitse klinik üstünlük çıkarılmaz. Haftada tarihler birbirinin alternatifi olarak sıralanmaz.

**Kurgusal sınamalar.** [Otomatik testlerde](../tests/test_desktop_menu.py) eşit gramda armut, elma, yumurta ve tavuk için 24 öncelik sırası ayrı kesir hesabıyla karşılaştırıldı. Dört içerik de en az bir sırada birinci oldu. Sıra değişirken aynı dört içerik aramada kaldı. Tarihe özgü hedefler, kilit, eski onay ve yinelenen kayıt denetimleri geçti. Ayrıca geçici katalogla 24 sıranın her birinde üç ek deneme yapıldı. Gerçek sıfır toplam KH kabul edildi ve katkısı bilinmeyen seçenek elendi. Yedinci günde kilitli öğünün tek başına sınırı aşması tarihi belirten hatayla durdu. Yalnız son gün hedefe erişilemediğinde kısmi hafta ve alışveriş listesi sunulmadı.

**Masaüstü denemesi.** Windows geliştirme derlemesi geçici WebView2 profili ve depodaki USDA arşivinden hazırlanmış geçici katalogla çalıştırıldı. 900 piksel genişlikte 24 sıralama için sütun başlıkları ve üçer adayın enerji düğmeleri tablodaki enerji değerleriyle eşleşti. Örnek hedeflerle enerji ilk sıradayken ilk aday 1.746,82 kcal ve 91,718 g protein içeriyordu. Protein öne alındığında 1.734,32 kcal ve 86,773 g protein içeren aday ilk sıraya geldi. [Ekran görüntüsü](images/menu-target-priority.png)

1–7 Ocak denemesinde son güne özel protein aralığı yalnız o tarihte gösterildi. Son günü yenileme ve geri alma, ardından günlük alternatiften 11 satırı editöre aktarma, geri alma ve yineleme doğrulandı. Katalog dosyasının içeriği değişmedi. Geçici profillerde sodyum ve toplam KH için dört ek sınama her öncelik sırasıyla tekrarlandı. Günlük birleşik sınırlar, haftalık birleşik sınırlar, tek günde sodyum eşitliği ve son gün KH sınırı için 96 deneme geçti.

**Çalışma kaydı.** 00.16–00.27 TSİ arasında ayrılan 15 dakikanın yaklaşık 11 dakikası kullanıldı. Python 3.13 ile 1.570 ana test ve 60 ek test, Edge ile 68 test ve Rust bağlantı testi geçti. Kurulum paketi sınanmadı. Bu kontroller yazılım davranışını kapsar. A4 kapsamındaki bağımsız klinik inceleme açık.

### 2 Ocak 2027 · S48 Haftada tek gün için alternatif seçme

**Plan.** 01.32 TSİ itibarıyla 15 dakika ayrıldı. M01, M09, M10, M11, M12 ve M15 kapsamında mevcut tek gün yenilemesini koru. Aynı haftada diğer altı tarih değişmeden seçilebilecek en fazla üç farklı içeriği, hedeflere göre sıraları ve elenme nedenleriyle göster. A4 bağımsız incelemesi açık.

| Kurgusal deneme | Beklenen sonuç |
|---|---|
| İçerik başka tarihte farklı gramlarla kullanılmış | Aynı içerik tekrar önerilmez. |
| Denetlenen ilk satır komşu günde veya haftalık sınırda | Her seçenek tek gerekçeyle sayılır. Sınırlar gevşetilmez. |
| Birden fazla geçerli seçenek | Sıralama korunur. Seçimden önce hafta değişmez. Seçimden sonra diğer altı tarih aynıdır. |
| Sabit tarih, eski önizleme, başka tarihin seçeneği veya gecikmiş yanıt | Değişiklik uygulanmaz. |
| Geçerli seçenek yok | Eleme sayıları görünür. Hafta ve alışveriş listesi korunur. |

**Uygulama.** [Tek gün seçenekleri](desktop.md#tek-gün-için-alternatif-seçme) yalnız istek üzerine hesaplanır. Python önce yedi günlük seçimi, arama girdilerini ve katalog içeriğini yeniden doğrular. [Hafta servisi](../app/services/menu_week.py) seçilen tarihin sıralanmış, içerik bazında tekilleştirilmiş adaylarını tarar. Mevcut adayı atlar. Başka günde aynı içerik, komşu günde aynı ilk satır ve haftalık tekrar üst sınırı sırasıyla denetlenir. Sayılar birbirini dışlar. İlk üç uygun aday sunulur. İlk ve son gün birbirine komşu sayılmaz.

[Masaüstü servisi](../app/services/desktop_week.py) seçeneğin kimliğini haftaya, tarihe, aday sırasına ve yeniden hesaplanan içeriğe bağlar. Seçim sırasında uygunluk ve kimlik yeniden denetlenir. Yeni haftanın alışveriş listesi özgün satırlardan hesaplanır. İnceleme ve seçim salt okunurdur. SQL ve şema değişmedi. Önizlemede tarih değişikliği, sabitleme ve geri alma seçenek panelini kapatır.

**Denemeler.** [Bağımsız karşılaştırmada](../tests/test_menu_week.py) 30 kurgusal hafta ve 210 gün için her olası tek gün değişikliği ayrı ayrı sınandı. Geçerli seçenek sayıları ve ilk üç sıra eşleşti. [Servis testinde](../tests/test_desktop_menu.py) başka günün seçeneği, değiştirilmiş katalog, sabit gün ve önceki haftadan gelen seçim reddedildi. Birleşik sodyum ve toplam KH senaryosu ayrıca 24 hedef sırasının tümünde geçti.

**Windows geliştirme derlemesi.** Geçici USDA kataloğunda 1–7 Ocak için protein öncelikli hafta oluşturuldu. 7 Ocak için 12 farklı içerikten mevcut menü çıkarıldı. Altı içerik başka tarihteydi, iki içerik komşu gün tekrarı nedeniyle elendi. [Üç seçenekten ikincisi](images/week-day-options.png) seçildi. Diğer altı günün toplamları korundu. Geri alma, yineleme, seçilen günü editöre aktarma ve 11 satırı tek adımda geri alma denendi. Katalog dosyası değişmedi.

Yedi tarihin her birinde ilk alternatifin elle seçilmesi **Yalnız bu günü yenile** ile aynı öğün satırlarını ve günlük toplamları verdi. Geçerli alternatif sayıları tarih sırasıyla 3, 4, 1, 2, 3, 2 ve 3 oldu.

**Çalışma kaydı.** 01.32–01.39 TSİ arasında ayrılan 15 dakikanın yaklaşık 7 dakikası kullanıldı. Python 3.13 ile 1.574 ana test ve 60 ek test, Edge ile 70 test ve Rust bağlantı testi geçti. Kurulum paketi ve bağımsız klinik inceleme bu denemenin dışında kaldı.

### 2 Ocak 2027 · S49 Alışveriş farkı ve S50 paket maliyeti

**Plan.** 01.57 TSİ itibarıyla 15 dakika ayrıldı. M01, M02, M08 ve M11 kapsamında tek gün seçimini değiştirmeden önce haftalık net malzeme farklarını ve tamamlanmış satın alma hesaplarının etkisini göster. Menü sıralaması ve kayıtlar değişmemeli. A4 bağımsız incelemesi açık.

| Kurgusal deneme | Beklenen sonuç |
|---|---|
| Haftalık 100 g net miktar 150 g olur. 80 g net için 100 g çiğ, paket 125 g ve fiyat 12,05 TL | 125 g yerine 187,5 g çiğ ürün, bir yerine iki paket, 12,05 TL artış |
| Hazır ürün listeden çıkar, farklı hazırlama biçimi eklenir | Eski ölçüm yeni ürüne taşınmaz. Eksik fiyatla toplam fark bildirilmez. |
| İki miktar ekranda aynı görünür, kesirler farklıdır | Değişiklik görünür. Paket sayısı tam haftalık miktardan hesaplanır. |
| Hesap değişir, yanıt gecikir veya eski seçenek kullanılır | Eski fiyat veya ölçüm yeni seçime uygulanamaz. |

**S49 · Net fark.** [Hafta servisi](../app/services/desktop_week.py) geçerli haftayı yeniden doğrular. Her seçenek için aynı altı günü koruyup yalnız seçilen günü değiştirerek malzemeleri iki hafta için ayrı ayrı toplar. Doğrudan besinler ve tarif malzemeleri FDC kimliği ve kaynak çiftiyle eşleştirilir. Karşılaştırma ve fark hesabı tam kesirlerle yapılır. Eklenen veya çıkarılan malzemenin bulunmadığı taraf açıkça gösterilir. Sadece önizleme yapıldığında hafta ve liste değişmez.

**S50 · Satın alma etkisi.** Açık haftaya ait tamamlanmış hesapların ölçüm, paket ve fiyat girdileri yeniden doğrulanır. Python, çiğ gramları haftalık net toplamdan hesaplar. İki haftanın paket sayıları ayrı ayrı yukarı yuvarlanır. Paket sayısı farkı birim fiyatla tam kuruş üzerinden çarpılır. Değişen malzemelerin herhangi birinde fiyat eksikse toplam fark bildirilmez. Gerçek sıfır fiyat korunur. Değişmeyen satırlar toplam farkı etkilemez. Fiyat ve bütçe aday sıralamasına girmez. Karşılaştırma girdileri seçeneğe bağlanır. Ölçüm değişikliği veya geciken satın alma yanıtı eski karşılaştırmayı geçersiz kılar. Satın alma girdileri arşive yazılmaz. SQL ve şema değişmedi.

**Denemeler.** [Kesir ve paket testlerinde](../tests/test_week_impact.py) 0,3328 g ve 1/3 g aynı iki ondalığa yuvarlandı. 80 g net için 100 g çiğ ürün ve 0,416 g paketle ikinci miktar iki paket gerektirdi. Fark 1/1875 g olarak korundu. Farklı kaynaklar, sıfır fiyat ve büyük kuruş toplamları sınandı. [Servis testleri](../tests/test_desktop_menu.py) her seçeneğin beklenen malzeme farklarını o seçimin ürettiği listeyle karşılaştırdı. Eski seçenek değiştirilmiş ölçümle kullanılamadı.

**Windows geliştirme derlemesi.** 900 piksel genişlikte geçici USDA kataloğuyla 7 Ocak alternatifleri açıldı. Üç seçenekte sırasıyla 3, 8 ve 6 malzemenin miktarı değişti. İlk seçenekte 100 g paket, bire bir çiğ ve net ağırlık ile 12,05 TL ortak paket fiyatı kullanıldığında maliyet değişmedi. Salatalık paketine 24 TL girildiğinde [11,95 TL azalış](images/week-shopping-impact.png) bağımsız paket hesabıyla eşleşti. Seçme ve geri alma sonrasında eski fiyatlar kullanılmadı. Geçici katalog değişmedi.

**Çalışma kaydı.** 01.57–02.04 TSİ arasında ayrılan 15 dakikanın yaklaşık 7 dakikası kullanıldı. Python 3.13 ile 1.582 ana test ve 60 ek test, Edge ile 72 test ve Rust bağlantı testi geçti. Kurulum paketi sınanmadı. Fiyat ve ölçüm dayanaklarının bağımsız doğrulaması ve A4 klinik incelemesi kapsam dışındaydı.

### 2 Ocak 2027 · S51 Haftalık bütçe karşılaştırması ve S52 eksik fiyatlar

**Plan.** 02.06 TSİ itibarıyla 12 dakika ayrıldı. M01, M02, M10 ve M11 kapsamında her gün alternatifinin yedi günlük maliyetini mevcut haftayla karşılaştır. Eksik fiyatın hangi kaynak ve hazırlama biçimine ait olduğunu göster. Bütçe tarayıcıda kalmalı, fiyat girişleri menü sırasını etkilememeli. A4 bağımsız incelemesi açık.

| Kurgusal deneme | Beklenen sonuç |
|---|---|
| Aynı fiyatı eksik malzeme iki haftada da değişmeden var | Değişimin bedeli bilinebilir. İki haftanın da toplamı bilinmez. |
| Eksik fiyatla bilinen tutar bütçeye eşit veya bir kuruş fazla | Eşitlikte uygunluk doğrulanamaz. Fazla tutar en az bir kuruş aşım olarak gösterilir. |
| Ücretsiz ürün, boş fiyat ve sıfır bütçe | Girilmiş sıfır sayılır, eksik fiyat sıfıra dönüştürülmez. |
| Aynı FDC koduyla iki farklı hazırlama biçimi | Yalnız seçilen satırın formu açılır, girilmiş alanlar korunur. Yeni ürünlerde yanlış forma bağlantı verilmez. |
| Bütçe değişikliği ve geri alma | Açık karşılaştırma yerel olarak güncellenir. Hafta değişimi önceki bütçeyi temizler. |

**S51 · Haftalık karşılaştırma.** [Hafta servisi](../app/services/desktop_week.py) yedi günün paket sayılarını mevcut hafta ve her seçenek için ayrı hesaplar. Değişmeyen malzemeler de haftalık tutara girer. Eksik fiyat varsa yalnız bilinen ara toplam ve fiyatlandırılan malzeme sayısı gösterilir. Değişen satırların tümü fiyatlıysa iki haftanın toplamı bilinmeden de fark hesaplanabilir. Python tam kuruş değerlerini metin olarak döndürür. [Karşılaştırma tablosu](../desktop/src/WeekCostComparison.tsx) bu değerleri ve girilen bütçeyi `BigInt` ile karşılaştırır. Bütçeyi değiştirmek Python isteği başlatmaz. Seçenek sırası korunur.

**S52 · Eksik fiyatlar.** Mevcut hafta ve seçilen alternatifte eksik olan ürünler FDC kimliği ve kaynak çiftiyle birleştirilir. [Alışveriş listesi](../desktop/src/WeekShopping.tsx) eşleşen satın alma formunu açıp odağı ilk boş alana taşır. Yalnız alternatifte bulunan ürüne mevcut haftada fiyat atanamaz. Bütçe ve ölçümler haftanın önizlemesine aittir. SQL ve şema değişmedi.

**Denemeler.** [Birim testleri](../tests/test_week_impact.py) ücretsiz ürünü eksik fiyattan ayırdı ve büyük tam sayıların korunduğunu doğruladı. [Servis testleri](../tests/test_desktop_menu.py) öngörülen tutarları seçimin oluşturduğu haftanın paket hesabıyla karşılaştırdı. [Edge testleri](../desktop/tests/menuGenerator.spec.ts) kısmi tutar bütçeye eşitken belirsizliği, bir kuruş fazlayken asgari aşımı, geçersiz bütçeyi ve aynı kodun iki hazırlama biçiminde yarım girişlerin korunmasını sınadı.

**Windows geliştirme derlemesi.** Geçici katalogda 1–7 Ocak 2027 için 13 malzemenin haftalık miktarları 100 g paketlere ayrı ayrı yuvarlandı. Kurgusal fiyatlarla bağımsız hesap 1.168,45 TL verdi. [Tablodaki](desktop.md#haftalık-maliyetleri-karşılaştırma) ilk seçenek 1.156,50 TL bütçeye eşit çıktı. Diğer seçenekler bütçeyi 24,10 TL ve 36,05 TL aştı. 900 piksel genişlikte yatay taşma görülmedi. Seçim ve geri alma sonrasında bütçe ve ölçümler temizlendi. Geçici katalog bayt düzeyinde değişmedi.

İkinci Windows denemesinde sıfır bütçe ve tek ücretsiz ürünle 0,00 TL ara toplam görüldü. Kalan 12 fiyat eksik olduğu için bütçeye uygunluk doğrulanamadı. Yalnız bu 12 satır için **Hesaba git** düğmesi gösterildi.

**Çalışma kaydı.** 02.06–02.16 TSİ arasında ayrılan 12 dakikanın yaklaşık 10 dakikası kullanıldı. Python 3.13 ile 1.586 ana test ve 60 ek test, Edge ile 74 test ve Rust bağlantı testi geçti. Kurulum paketi sınanmadı. Denemeler kurgusal fiyat ve ölçümlerle yazılım davranışını kapsadı. A4 bağımsız klinik incelemesi açık.

### 2 Ocak 2027 · S53 Seçeneğe özel satın alma hesabı ve S54 son eksik fiyat

05.37 TSİ itibarıyla uygulama ve doğrulama için 12 dakika ayrıldı. M01, M02, M08, M10 ve M11 kapsamında haftayı değiştirmeden yeni malzemeyi fiyatlandırmayı ve yalnız bir fiyat eksikken bütçenin izin verdiği paket fiyatını göstermeyi hedefliyoruz. A4 bağımsız incelemesi açık.

| Kurgusal deneme | Beklenen sonuç |
|---|---|
| Haftaya yeni giren 100 g hazır ürün için 80 g net başına 100 g çiğ ürün, 100 g paket, 12,05 TL fiyat | 125 g çiğ ürün ve iki paket için 24,10 TL. Mevcut haftanın tutarı ve aday sırası korunur. |
| Kalan bütçe 24,11 TL ve yalnız iki paketlik bir satırın fiyatı eksik | Paket başına en çok 12,05 TL. Fiyat girilene kadar haftalık toplam bilinmez. |
| İki eksik fiyat, bilinmeyen paket sayısı veya aşılmış bütçe | Paket fiyatı sınırı gösterilmez. |
| Başka hazırlama biçimi, görünmeyen aday, eski ölçüm veya geciken yanıt | Yanlış fiyat kabul edilmez. Önceki seçenek yeni ölçümle uygulanamaz. |

**S53 · Yeni ürünler.** [Hafta servisi](../app/services/desktop_week.py) yalnız gösterilen alternatiflerdeki doğrudan besin ve tarif malzemelerinden mevcut haftada bulunmayan FDC ve kaynak çiftlerini çıkarır. Yeni ölçümleri bu kümeyle sınırlar. Aynı ürün birden çok seçenekte geçiyorsa her haftanın miktarını ve paket sayısını ayrı hesaplar. Seçim kimliği, mevcut ve ek ölçümleri kapsar. Geçersiz ölçüm düzeltilebilir. Katalog değişikliği ise önizlemeyi geçersiz kılar. Sıralama, SQL ve şema değişmedi.

**S54 · Son eksik fiyat.** [Karşılaştırma tablosu](../desktop/src/WeekCostComparison.tsx) mevcut hafta ve her seçenek için eksik fiyatları ayrı inceler. Tek eksik satırda paket sayısı biliniyorsa ve ara toplam bütçeyi aşmıyorsa kalan kuruşu paket sayısına `BigInt` ile böler. Bölümün tam kısmı paket fiyatının üst sınırıdır. Bu değer maliyete eklenmez. Bütçe tarayıcıda kalır.

**Windows geliştirme derlemesi.** Edge ile React ekranı geçici USDA kataloğundaki Python servisine bağlandı. Kurgusal 1–7 Ocak haftasında fiyatlı dokuz malzeme toplam 21,00 TL tuttu. Yedinci günün ilk alternatifinde bir ürün çıktı ve iki paket domates eklendi. Sıfır gram reddedildi. Düzeltilen ölçümle [20,00 TL ara toplam ve 12,05 TL paket sınırı](desktop.md#tek-fiyat-eksikken-bütçe) görüldü. Paket fiyatı 12,05 TL girilince 44,10 TL toplam, 23,10 TL artış ve bir kuruş kalan bütçe elde edildi. İkinci seçeneğin eksik fiyatı korunuyordu. İlk seçenek uygulandığında altı tarih korundu. Geri alma bütçeyi temizledi. 900 piksel genişlikte yatay taşma görülmedi. Geçici katalog bayt düzeyinde değişmedi.

**Tarif denemesi.** Ayrı bir geçici katalogda yedi günün her biri için üçer alternatif sınandı. Her birinde mercimek çorbasının altı malzemesi yeni ürün olarak fiyatlandırıldı. Kurgusal 80 g net / 100 g çiğ oranı ve 1 g paketle 5/6 g net katkı 25/24 g çiğ alıma ve iki pakete karşılık geldi. 21 seçeneğin tümünde seçim sonrası listeden kesirlerle ayrı hesaplanan toplam ve maliyet farkı önizlemeyle eşleşti.

**Çalışma kaydı.** 05.37–05.50 TSİ arasında yaklaşık 13 dakika kullanıldı. Ayrılan 12 dakika, hata ve iptal kontrollerinin ardından testler yeniden çalıştırılırken aşıldı. [Python servis testleri](../tests/test_desktop_menu.py) ve [Edge senaryoları](../desktop/tests/menuGenerator.spec.ts) dahil 1.587 ana Python testi, 60 ek test, 77 Edge testi ve Rust bağlantı testi geçti. Kurgusal girdilerle hesaplama ve arayüz davranışı denetlendi. Gerçek fiyatlar ve ölçüm dayanakları doğrulanmadı. Kurulu paket sınanmadı. A4 bağımsız klinik incelemesi açık.

### 2 Ocak 2027 · S55 Kural envanteri ve S56 hipertansiyon doğrulama dosyası

05.54 TSİ itibarıyla kaynak karşılaştırması, kurgusal örnekler, yazılım ve testler için 15 dakika ayrıldı. İlk açık aşama A4. M01, M02, M03, M04, M05, M10, M11, M13 ve M15 için otomatik aramanın hangi girdiye dayandığını ve nerede durduğunu kaydet. Dış uzman kararını ayrı tut.

**Önceden belirlenen kontroller.** 1.500 mg besin katkısına dışarıdan 1,25 g standart tuz eklendiğinde toplam 2.000 mg olur. Açık üst sınırda elenir, kapalı sınırda kalır. Dış tuz tek başına sınıra eşitse açık sınırda arama başlamaz. Kapalı sınırda yalnız tam ve sıfır katkı geçer. Kaynağı 160 yazdırılabilir karakter olan beyan kabul edilmeli. 161 karakter veya satır içi kontrol karakteri iki giriş yolunda da reddedilmeli. Altı porsiyonluk ders çorbasında bir porsiyon ve 1,25 g dış tuz toplamı 10079/12 mg olmalı.

**S55.** [Envanter](menu-rules.md) günlük hedefleri, katalog ve birim kurallarını, sodyum ile toplam KH denemelerini ve birleşim koşullarını kaynaklarıyla eşleştirir. [Kaynak testleri](../tests/test_sources.py) altı bağlantıyı ve yerel SR Legacy arşivindeki altı ögenin kimlik ve birimlerini denetler. Otomatik üretimde kullanılmayan profil ve rapor kuralları ayrı gösterilir.

**S56.** [Hipertansiyon doğrulama dosyası](menu-sodium-validation.md) ve [sabit beklentiler](menu-sodium-validation.csv) hazırlandı. NA-03 kaynağı artık bellek içi denemede ve masaüstünde aynı Python işlevinde denetleniyor. Önceden yalnız masaüstünde uygulanan metin sınırı iki yolda da geçerli. 16 satırın tamamında kesir hesabı ve servis kararı eşleşti. Katalogdaki tarif tuzu ile dış tuz ayrı sayıldı. Gerçek Python servisine bağlanan Edge denemesinde 858,2 mg toplam için açık ve kapalı sınırlar, iki onay, iptal, geri alma ve yineleme kontrol edildi. SQL veya şema değişmedi.

**Çalışma kaydı.** 05.54–06.08 TSİ arasında ayrılan 15 dakikanın yaklaşık 14 dakikası kullanıldı. Ek taramada 1.152 birleşim ayrı hesapla eşleşti. İlk tam çalışmada WHO kılavuzu eklenince konsolun 24 kaynak bekleyen testi başarısız oldu. Beklenti 25 kaynak ve 12 kural olarak düzeltildi. Son çalışmada 1.607 ana Python testi, 60 ek Python testi, 77 Edge testi ve bir Rust bağlantı testi geçti. S55 envanteri ve S56 teknik dosyası hazır. A4 dış uzman kararı, A5 klinik birleşim değerlendirmesi ve kurulu paket kabulü açık.

### 2 Ocak 2027 · S57–S60 Öğün dağılımı ve seçim gerekçeleri

**Plan.** 06.11 TSİ itibarıyla uygulama ve denemelere 20 dakika ayrıldı. S57 için günlük toplam KH ve öğün paylarını etkin sınırlarla, S58 için aynı adayın tarihli sodyum ve KH beyanlarını birlikte göster. S59 için iki koşulun ayrı ayrı sağlanabildiği ama ortak aday bulunamadığı aramayı açıkla. S60 için hedef önceliğini ve günlük aday sırasını seçilen gün ve değişim önizlemesinde göster.

**Beklenen sonuçlar.** K1–K7 ve H1–H4 için payda adayın gerçek toplamı olmalı, sıfır ve kesirli sınırlar korunmalı. B1–B4 için dış tuz bir kez eklenmeli, açık uçta eşitlik ihlal sayılmalı. Eksik veriden çatışma çıkarılmamalı. M05, M10, M11 ve M13 için kilit, yeniden denetim ve onay korunmalı. A4 ve A5 dış incelemesi açık.

**S57 ve S58.** [Birleşik denetim örnekleri](menu-carbs.md#birleşik-denetim-örnekleri) üç öğündeki KH paylarını ve aynı aday için dış tuz dahil günlük sodyumu gösterir. [Karar tablosu](../app/services/menu_review.py) gerçek öğün ve gün miktarlarına göre her bağlayıcı sınıra uzaklığı hesaplar. Yalnız veri tamlığını kontrol eden örtük sıfır sınırı listelenmez. Hesapta, arama motorunda ve klinik kapsamda yeni eşik yok.

**S59.** M02, M04 ve M15 için [çatışma ekranı](images/menu-conflict.png) eksik veriyi dışarıda bırakır. Diğer zorunlu koşulları geçenler arasında yalnız KH ve yalnız sodyum ihlali ayrı örneklerde görülürse ve ortak çözüm yoksa iki kaynak ve kural kimlikleri gösterilir. Tek ihlalde ilk sınırın hangi miktarla kaçırıldığı görünür. Aynı anda birden fazla sınırı ihlal eden birleşimlerden yapay bir yakınlık değeri türetilmez. Sonuç yalnız taranan seçenekler için geçerlidir.

**S60.** M01, M05, M10, M11 ve M13 için [seçim gerekçeleri](desktop.md#menü-seçim-gerekçeleri) hedef önceliğini, zorunluluğu, kilitleri ve aynı günün ilk adayından ayrılan ilk ölçütü açıklar. Haftalık değişim önerisi kabulden önce incelenebilir. Önizleme plan arşivini, PDF'yi veya SQLite şemasını değiştirmez.

**Editör denemesi.** 900 piksel genişlikte Edge, gerçek Python servisi ve geçici SR Legacy kataloğu kullanıldı. İki porsiyonlu örnekte 858,2 mg için açık ve kapalı sınır sonuçları, onaydan vazgeçme, uygulama, geri alma ve yineleme doğrulandı. 2–8 Ocak tarihli ikinci denemede son günün dış tuzu 0 g, diğerlerininki 1 g idi. Aynı besin sınırını kullanan yedi gün arasında son günün beyanı korundu. Seçilen değişimin açıklaması önizlemeyle birebir eşleşti. İki denemede de geçici katalog ve vaka dosyaları değişmedi.

**Çalışma kaydı.** 06.11–06.25 TSİ arasında ayrılan 20 dakikanın yaklaşık 14 dakikası kullanıldı. 16 aramadaki 128 birleşimin eleme dağılımları ayrı hesapla eşleşti. Çözümü bilinen 10 aramanın 10'unda aday bulundu. İki aramada ayrı ayrı sağlanabilen koşullar birlikte karşılanamadı. Dört aramada hiçbir seçenek sodyum koşulunu sağlamadı. İlk tam çalışmada haftalık satırın günlük alternatif karşılaştırması içermemesi gerektiğini denetleyen test başarısız oldu. Tarih içi karşılaştırma ayrı açıklama alanına taşındı. Son turda 1.608 ana Python testi, 60 ek Python testi, 79 Edge testi ve bir Rust bağlantı testi geçti. A4 ve A5 bağımsız incelemesi ile kurulu paket kabulü açık.

### 2 Ocak 2027 · S61 Aynı birleşimde birden çok KH ihlali

**Plan.** 12.45 TSİ itibarıyla geliştirme ve testler için 10 dakika ayrıldı. M02, M04 ve M15 kapsamında, sodyum koşulunu geçen ancak birden fazla KH sınırını birlikte ihlal eden birleşimleri çelişki ekranında ayrı göster. Arama sırasını, eşikleri ve onay akışını koru.

**Beklenti.** [Üç öğünlü örnekte](menu-carbs.md#tekrar-hesaplanabilir-deneme) dış katkı 0 mg ve sınır < 1.400 mg iken 40 g seçeneği hem günlük 35 g hem ikinci öğündeki 8 g alt sınırını kaçırır. Bu tek birleşim iki kez sayılmamalı. 75 g seçeneği yalnız öğün alt sınırını kaçırır. Sodyumu da aşan veya eksik veri içeren birleşimler bu iki gruba girmemeli.

**Uygulama.** [Arama motoru](../app/engine/menu_search.py) tek ögeye ait birden fazla ihlali, birlikte karşılanmayan kural kimliklerine göre gruplar. İndeksli aramada son öğün seçeneklerinin bit maskelerini ayırır. Tam taramada aynı kimlikleri sıralayıp sayar. [Önizleme](../app/services/menu_review.py) sodyum ve KH çelişkisinde en sık görülen beş ayrı KH grubunu ve kalan birleşim sayısını döndürür. Eşit sayıda kural kimliklerinin sırası kullanılır. Menü seçimi, sıralama, SQL ve şema değişmedi.

**Denetim.** Bellek içi ek taramada dört öğünün her birinde (toplam KH g, sodyum mg) çiftleri (0, 4), (2, 2) ve (4, 0) olarak seçildi. İkinci öğünün ortanca seçeneğinde sodyumun bilinmediği durum da sınandı. Günlük KH alt sınırı ve sodyum üst sınırı için ayrı ayrı 4, 8, 12 değerleri, sodyum için iki işaret ve her öğün için ≥ 2 veya ≤ 2 g KH denendi. 576 arama ve 46.656 birleşimde doğrudan tam sayı hesabı, indeksli arama ve tam tarama eşleşti. 7.776 birleşim eksik kaldı. 10.608 birleşim yalnız KH için birden çok koşulu kaçırdı.

**Ekran kontrolü.** Geçici katalog ve kurgusal vaka ile üretilen Python yanıtı Edge'deki [çelişki ekranına](images/menu-kh-overlap.png) aktarıldı. Sekiz birleşimden üçü yalnız sodyum, ikisi yalnız KH, üçü her ikisi nedeniyle elendi. 40 ve 75 g seçenekleri beklendiği gibi ayrıldı. 900 pikselde yatay taşma görülmedi. Geçici katalog ve vaka dosyalarının içeriği değişmedi.

**Geniş tarama.** İlk iki öğünde 0–49, üçüncüde 0–99 tam sayı seçenekleri aynı sayıda g KH ve mg sodyum verdi. Kurgusal günlük koşullar ≥ 100 g KH ve < 100 mg sodyum, üç öğünün her birinde ≥ 25 g KH idi. 250.000 birleşimden 127.500'ü yalnız KH, 43.950'si yalnız sodyum, 78.550'si her iki öge nedeniyle elendi. Yalnız KH grubunda 2.925 birleşim tek sınırı kaçırdı. Kalan 124.575 birleşimin yedi ihlal grubuna dağılımı ayrı tam sayı hesabıyla eşleşti.

**Çalışma kaydı.** 12.45–12.51 TSİ arasında ayrılan 10 dakikanın yaklaşık 6 dakikası kullanıldı. 1.609 ana Python testi, 60 ek Python testi, 80 Edge testi ve bir Rust bağlantı testi geçti. Kurgusal örneklerde sayım ve gösterim doğrulandı. Yeni klinik eşik eklenmedi. A4 ve A5 bağımsız incelemesi ve kurulu paket kabulü açık.

### 2 Ocak 2027 · S62–S65 Aday bulunamadığında öğün ve gün denetimi

**Plan.** 13.00 TSİ itibarıyla geliştirme ve doğrulamaya 15 dakika ayrıldı. M01, M02, M04, M05, M11 ve M15 kapsamında tek tek öğünlerin hangi koşullarda elendiğini, öğünleri geçen birleşimleri hangi günlük sınırların elediğini ve ilgili girişlere nasıl dönüleceğini göster. Tarihli ve ortak koşulları, eksik veriyi ve kilitleri koru.

**Beklenti.** Bir öğünde 50, 100, 150 g armut ve 50–70 kcal öğün sınırı kullan. 28,5 ve 85,5 kcal öğünde elenir. 57 kcal öğün sınırını geçer, günlük 60–61 kcal koşulunda elenir. İkinci bir öge aynı birleşimi elerse günlük sayım değişmemeli. Bir öğünde seçenek kalmazsa günlük ihlal grubu oluşmamalı. İlgili alana dönmek girdileri değiştirmemeli. Düzenleme önceki onayı kaldırmalı.

**S65 · 13.07 TSİ.** İlk ekran denemesinde öğünleri geçen 384 birleşimin genel aralığı her satırda tekrarlandı. Ayrılan süre içinde bu gösterimi her grubun kendi alt ve üst değerleriyle değiştir. Örneğin enerji hedefinin altında kalan bir grubun en yüksek enerjisi hedefin altında olmalı. Aynı grupta iki ögenin uçları farklı birleşimlerden gelebilir.

**S62 · Öğünler.** [Python servisi](../app/services/menu_limits.py) veri eksiklerini ve dışlanan seçenekleri öğün ihlallerinden ayırır. Tam verili seçenekler, aynı anda ihlal ettikleri öğün koşullarına göre gruplandırılır. En sık görülen üç grubun her biri için bir seçeneğin bütün satırları gösterilir. Tek ihlalde sınıra en yakın, çoklu ihlalde ilk örnek kullanılır. Kilitli satırların katkısı korunur. Diğer gruplardaki seçenek sayısı ayrıca verilir.

**S63 ve S65 · Günler.** [Arama motoru](../app/engine/menu_search.py) yalnız verisi tam ve tüm öğün sınırlarını geçen birleşimleri günlük ihlal gruplarına ayırır. İndeksli yolda son öğün seçeneklerinin bit maskelerini, tam taramada ihlal edilen günlük kuralların sıralanmış kimliklerini kullanır. Her grupta her ihlal için kendi en düşük ve en yüksek değeri saklanır. Hiçbir aday yokken grup sayılarının toplamı, her öğünde kalan seçenek sayılarının çarpımına eşit olmalıdır. Servis bu eşitliği denetler ve en sık görülen beş grubun ayrıntılarını döndürür. Diğer birleşimler ayrıca sayılır.

**S64 · Editöre dönüş.** [Eleme ekranı](../desktop/src/MenuElimination.tsx) miktarı, sınırı veya hedefi değiştirmeden ilgili alanı açar. Tarihli KH koşulunda daha sıkı uç, eşitlikte ortak uç açılır. Sodyum satırında besinlere kalan değer ve beyanın kendisi ayrılır. Arama sırası, kabul kuralları, SQL ve şema değişmedi. Elenen örnekler önizlemede kalır.

**Ayrı hesap.** Üç başlangıç öğününde kahvaltı ≤ 450 kcal, günlük enerji tam 1.750 kcal ve günlük protein 80–90 g zorunlu seçildi. Diğer hedefler yalnız sıralama içindi. Yerel SR Legacy 2018-04 arşivinde `food_nutrient.csv` içinden 13 besinin 1008 ve 1003 değerleri okundu. Net gramlar ve 100 g başına değerlerle yapılan kesir hesabı 8 × 8 × 24 birleşimi kapsadı. Altı kahvaltı seçeneği 1.152 birleşimi eledi. Sınırı aşan en yakın kahvaltı 462,08 kcal idi.

| Kalan birleşimlerin kaçırdığı koşullar | Sayı | Enerji aralığı (kcal) | İhlal edilen protein koşulundaki aralık (g) |
|---|---:|---:|---:|
| Enerji ve protein alt sınırı | 146 | 1.372,98–1.730,18 | 58,784–79,904 |
| Enerji alt, protein üst sınırı | 138 | 1.291,98–1.649,93 | 90,044–112,869 |
| Yalnız enerji alt sınırı | 98 | 1.294,98–1.653,68 | — |
| Enerji üst, protein alt sınırı | 2 | 1.768,68–1.771,68 | 70,529–70,759 |

**Doğrulama.** Edge'deki [ekranın](images/menu-elimination.png) menü çağrıları geçici USDA kataloğu kullanan Python servisine bağlandı. Sayılar ve uçlar ayrı hesapla eşleşti. Kahvaltı alanına dönmek onayı korudu. İkinci kurgusal denemede kahvaltı üst sınırı 650 kcal, enerji 1.750–1.900 kcal ve protein yalnız sıralama hedefi olarak girildi. Yeniden onaylandığında sekiz içerik bulundu. İlk adayın 11 satırı uygulandı, geri almada boş taslak geri geldi. Katalog içeriği değişmedi. S61'deki 576 arama ayrıca tekrarlandı. 46.656 birleşimde 768 günlük grubun sayıları ve uç değerleri doğrudan tam sayı hesabıyla eşleşti.

**Haftalık denemeler.** 2–8 Ocak haftasında son güne özel 9.999 kcal hedefiyle 1.536 birleşim günlük adımda elendi. 3 Ocak seçiliyken bağlantı 8 Ocak'ın alanını açtı. Ortak hedef korundu. Tarihli koşul kaldırılıp yeniden onaylandığında yedi gün birlikte üretildi.

Geçici v3 örneğinde 1–7 Ocak haftasının son kahvaltısına kurgusal ≤ 0 g KH koşulu girildi. Sekiz kahvaltının en düşük toplam KH miktarı 34,2664 g idi. 1.536 birleşim öğün aşamasında elendi. İkinci denemede bu sınır 200 g, son günün sodyum koşulu ≤ 400 mg ve plan dışı tuz 1 g olarak girildi. Besinlere kalan sınır 0 mg olduğundan 456,3–834 mg aralığındaki tüm birleşimler günlük adımda elendi. KH ve sodyum bağlantıları doğru tarih ve girişleri açtı. Uçlar SR Legacy 1005 ve 1093 kayıtlarıyla ayrıca hesaplandı. Katalog ve vaka dosyaları bayt düzeyinde korundu.

**Çalışma kaydı.** 13.00–13.12 TSİ arasında ayrılan 15 dakikanın yaklaşık 12 dakikası kullanıldı. 1.614 ana Python testi, 60 ek Python testi, 81 Edge testi ve bir Rust bağlantı testi geçti. Ek Edge denemelerinde menü çağrıları gerçek Python servisine yönlendirildi. Kurulu Tauri paketi sınanmadı. Doğrulama kurgusal girdiler, yazılım kararları ve yerel arşivdeki değerlerin aritmetiğiyle sınırlı. A4 ve A5 bağımsız incelemesi açık.

### 2 Ocak 2027 · S66–S68 · Haftanın kurulamayan günleri

**Plan · 13.14 TSİ · 15 dakika.** Her gün için aday varken haftanın neden kurulamadığını göster. S66'da çakışan tarihlerdeki ayrı içerikleri ve ilk satır seçeneklerini say. S67'de yedi günlük önizleme ve yenileme ekranında dayanakları göster. S68'de geçici katalogda hesabı, ayarlara dönüşü ve eski haftanın korunmasını denetle. Bir üst sınırın kesin çözüm sayısı sanılması ve gramajın yeni içerik sayılması risklerini ayrı örneklerle sına.

**S66 · Hesap.** [Haftalık seçim](../app/services/menu_week.py) çakışmanın türünü ve ilgili tarihleri döndürür. Arama, her tarihte aynı ilk satır için en çok yedi içeriği dener. Açıklama sayıları ise o tarihler için tam günlük listelerden hesaplanır. Gramaj ve aynı öğündeki satır sırası içerik kimliğini değiştirmez. Aynı içerik iki ayrı ilk satırla görüldüğünde genel toplamda bir kez sayılır. Bir ilk satırın kullanım üst sınırı üç değerin en küçüğüdür.

- O besin veya tarifle başlayan farklı günlük içerik sayısı
- Kullanıcının belirlediği haftalık tekrar sınırı
- Seçeneğin bulunduğu tarihlerden art arda gelmeyecek biçimde seçilebilecek en çok gün sayısı

Genel üst sınır, satır sınırları toplamını, farklı içerik sayısını ve incelenen tarih sayısını aşamaz. Birlikte sağlanamayan koşullar için tek engel kanıtlanamadığında yedi günün tamamı gösterilir. Kısmi plan üretilmez.

**S67 · Masaüstü.** [Haftalık servis](../app/services/desktop_week.py) yalnız açıkça `explainWeek: true` isteyen çağrıya ayrıntı ekler. Bu alan seçim kimliğini değiştirmez. İlk denemede başarısızlık yanıtında yalnız açıklama vardır. Yenilemede önceki seçim ve alışveriş listesi ile birlikte geçici açıklama gelir. [Ekran](../desktop/src/WeekConflict.tsx) ilk yedi satırı ve varsa gösterilmeyen seçenek sayısını verir. [Tarih ve ayar bağlantıları](desktop.md#hafta-oluşmadığında-veya-yenilenemediğinde) alanı açar. Sabitleme, değişiklik ve yeniden onay kullanıcıya aittir. SQL ve şema değişmedi.

**S68 · Ayrı kontrol.** Üç başlangıç öğünündeki net gramlar ve yerel SR Legacy 2018-04 arşivindeki 1008 değerleriyle kesir hesabı yapıldı. 1.536 birleşim 12 farklı içeriğe ayrıldı. Akşamın ilk satırındaki alabalık, nohut ve tavuk seçeneklerinin her biri dört içerikte bulundu. Üç seçenekten oluşan tüm diziler ayrıca tarandı. Art arda aynı seçeneği kullanmadan ikişer günlük sınırla altı gün için 30 dizi, yedi gün için sıfır dizi bulundu. Üçer günlük sınırla yedi gün için 168 dizi bulundu. Bunlar yalnız ilk satır dizileridir.

**Edge ve Python.** [2–8 Ocak örneğinde](images/week-conflict.png) sınır iki günden üç güne elle değiştirilip yeniden onaylanınca yedi ayrı içerik oluştu. Kurgusal 1.746,82 kcal değerine tam uyan yalnız bir birleşim vardı. Bu koşul hem 3 hem 8 Ocak'a verildiğinde yalnız bu iki tarih gösterildi. Tek başına 8 Ocak'a verildiğinde hafta kuruldu. Tek gün ve toplu yenileme başarısız olduğunda yedi menü, seçim sırası, önizleme kimliği ve alışveriş listesi korundu. Bağlantıdan açılan 8 Ocak elle sabitlenince diğer altı gün değişti. Geçici katalog bayt düzeyinde aynı kaldı.

**Yenileme denetimi.** [Otomatik testte](../tests/test_menu_week.py) 300 kurgusal hafta için çözüm bulunup bulunmadığı doğrudan sıralamalarla karşılaştırılır. Çakışan tarihlerde her seçeneğin art arda gelmeyen gün sayısı tüm tarih alt kümeleriyle doğrulanır. Ek bir çalışmada 82027 tohumu ile 1.600 kurgusal yenileme denendi. 161 yenileme gerçekleşti. Kalanlarda 601 kez yeni seçenek kalmadı, 409 kez içerik, 406 kez komşuluk ve 19 kez tekrar sınırı engeli saptandı. Dört durumda yalnız koşulların birlikte sağlanamadığı gösterilebildi. Bildirilen tarihlerde 15.914 kısmi ve tam yerleşim tek tek kontrol edildi. Hiçbir geçerli yerleşim bildirilen üst sınırı aşmadı.

**Çalışma kaydı.** 13.14–13.26 TSİ arasında ayrılan 15 dakikanın yaklaşık 12 dakikası kullanıldı. 1.619 ana Python testi, 60 ek Python testi, 84 Edge testi ve bir Rust bağlantı testi geçti. Ek Edge denemelerinde menü çağrıları gerçek Python servisine bağlandı. Kurulu Tauri paketi sınanmadı. Kontroller kurgusal menülerde seçim, aritmetik, ekran davranışı ve geçici katalogla sınırlı. Yeni klinik kural eklenmedi. Bağımsız A4 ve A5 incelemesi açık.

### 2 Ocak 2027 · S69–S72 · Tek günün önündeki engeller ve iki günün içerik değişimi

**Plan · 13.56 TSİ · 15 dakika.** S69'da diğer altı günün hangi içerikleri ve ilk satırları engellediğini göster. S70'te tek gün seçeneği kalmadığında sabit günlere dokunmadan iki tarihin içeriklerini karşılıklı değiştirme olanağını denetle. S71'de iki günün kendi hedefleriyle hesaplanan porsiyonlarını ve alışveriş farkını seçimden önce karşılaştır. S72'de tarihli hedeflerin karışması, eski bir seçimin uygulanması ve haftalık tekrar risklerini bağımsız sayım ve geri alma denemesiyle sına. Değişiklik yalnız açık seçimle haftalık önizlemeye uygulanmalı.

## 11. Kabul senaryoları

| Kimlik | Kurgusal deneme | Beklenen kanıt |
|---|---|---|
| M01 | Aynı girdi iki kez çalıştırılır | Aynı sürümler ve ayarlarla aynı aday sırası ve gerekçe |
| M02 | Bir öge sıfır, diğeri bilinmiyor | Sıfır hesapta kalır, bilinmeyen zorunlu katkı uygun sayılmaz |
| M03 | Gram ve miligram karışır | Belgeli dönüşüm veya açık hata, sessiz birim kabulü yok |
| M04 | İki profilin aralıkları kesişmez | İki kural kimliği ve çelişen sınırlar gösterilir |
| M05 | Kilitli öğün tek başına sınırı aşar | Kilit korunur, ihlal açıklanır |
| M06 | Tarifin alt bileşeninde dışlanan ürün vardır | Tarif elenir, bileşen yolu görünür |
| M07 | Gerekli içerik bilgisi bilinmiyor | Uygunluk iddiası yok, elenme nedeni kayıtlı |
| M08 | Ev ölçüsüne yuvarlama sınırı aşırır | Yeniden denetim adayı reddeder |
| M09 | Arama yarıda kesilir | Süre aşımı veya iptal görünür, taslak değişmez |
| M10 | Önizleme sırasında danışan değişir | Eski sonuç görünmez ve uygulanamaz |
| M11 | Tarif veya hedef önizlemeden sonra değişir | Eski onay geçersiz, yeniden hesaplama gerekir |
| M12 | Yalnız bir farklı menü vardır | Tek sonuç ve çeşitlilik açıklaması gösterilir |
| M13 | Uygula, geri al, yinele, ayrı kaydet | Satırlar, gramlar, toplamlar ve kaynak kayıt korunur |
| M14 | Eski plan yeni katalogla açılır | Tarihsel sonuç korunur, yeni hesap ayrı seçim gerektirir |
| M15 | Bir gün sınırı aşar, hafta ortalaması uygun görünür | İlgili gün ayrı işaretlenir ve aday reddedilir |
| M16 | Yedekten ayrı dizine dönüş yapılır | Kayıtlı plan, kaynaklar ve sürüm bilgileri karşılaştırılır |

Testler [proje kurallarındaki](../AGENTS.md) geçici kökte yürütülür. Küçük örneklerde beklenen değerler üretim kodundan bağımsız hesaplanır. Otomatik test başarısı, klinik geçerlilik ve kullanıcı kabulü ayrı başlıklarda raporlanır.

## 12. Başarı ölçümü ve ilk çalışma listesi

- **Bağlayıcı ihlal** · Bağımsız kontrolde en az bir bağlayıcı ihlal bulunan sunulmuş aday sayısı. Kabul koşulu sıfır. Hiç aday sunulmadıysa başarı yüzdesi bildirme.
- **Çözüm bulma** · Bilinen çözümü olan örneklerden en az bir doğrulanmış aday dönenlerin oranı. Pay ve paydayı profil bazında yaz. Çözümsüz vakaları ayrı raporla.
- **İzlenebilirlik** · Uygulanan kurallardan kaynak, sürüm ve girdi bağlantısı tam olanların oranı. Bilinmeyen kaynakla etkin kural kabul edilmez.
- **Kullanılabilirlik** · Aynı kurgusal planı elle ve yardımlı hazırlama süresi, sonradan değiştirilen satırlar, iptal ve gerekçeleri. Hız kazanımını doğrulukla birlikte incele.
- **Performans** · Paketli uygulamada ilk açılış, katalog okuma, arama, son kontrol ve ekran çizimini ayrı ölç. Donanım, katalog büyüklüğü, tekrar sayısı, ortanca ve yeterli örnekle yüzde 95 dilimini kaydet.

### A0 için ilk çalışma listesi

1. [Mevcut modül durumlarını](module-status.md) ve kaynakları tarayıp üretime aday, yalnız bilgilendirici ve kapsam dışı kuralları ayır.
2. İlk profil için kaynak metni, düzeltmeleri ve kapsamı incele. Sodyum girdisi, ek tuz beyanı, birim ve aynı katkının iki kez sayılması için kural kartlarını doldur.
3. Eksiksiz gün, açıkça sıfır ek katkı, bilinmeyen ek katkı, eksik tarif, yanlış birim ve çelişen sınır için altı bağımsız örnek hazırla. Her birinin beklenen sonucunu koddan önce kaydet.
4. İlk küçük kataloğun besin ve tarif alanlarını, beklenen 64 kombinasyonu ve eleme gerekçelerini belirle. Bilimsel incelemesi açık kuralları çalıştırılabilir kapsamın dışında tut.
5. İlk değerlendirme kaydına tarih, ayrılan ve gerçekleşen zaman, incelenen kaynaklar, geçen senaryolar, açık riskler ve sonraki işi yaz.

### Karar kaydı

| Tarih | Karar | Durum |
|---|---|---|
| 30 Aralık 2026 | Hastalık profillerine göre otomatik menü üretimi NutriCore'un birinci hedefi ve en büyük çalışma alanı | Ürün önceliği kesinleşti |
| 30 Aralık 2026 | İlk araştırma konusu, profil sırası, örnek büyüklüğü ve alternatif sayısı | Tasarım önerisi, A0 incelemesinde değerlendirilecek |
