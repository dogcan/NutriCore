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
