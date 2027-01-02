# NutriCore masaüstü

## Günlük menü oluşturma

**Menü editörü → Günlük menü oluştur** paneli yalnız kurgusal eğitim günleri içindir. Arama için mevcut USDA SR Legacy kataloğu gerekir. Katalog eksikse panel uyarı verir. Dosya oluşturmaz. Hastalık profili, alerjen, intolerans veya çapraz temas açısından otomatik uygunluk kararı vermez.

1. Editörde öğün adlarını ve saatlerini gir. Dolu öğünler başlangıçta kilitlidir. Korumak istediğin öğünde **Öğünü kilitle** seçili kalsın. Diğerlerinde hazır bir şablon, **Kendi gruplarım** veya **Tek satırı değiştir** seç. En az bir öğünün kilidi açık olmalı.
2. **Besin ve gramları seç** bölümünde izin verdiğin miktarları işaretli bırak. Her gruptan bir seçenek kullanılır. Örneğin aynı gruptaki iki yumurta miktarından yalnız biri seçilir. **Katalogdan seçenek ekle** ile başka besin veya kayıtlı tarif ekleyebilirsin. Gramlar katalogdaki hazırlama biçimine aittir.
3. Enerji, protein, toplam karbonhidrat ve yağ için birer değer ya da aralık yaz. **Örnek hedefleri doldur** kurgusal deneme sayılarını getirir. Bir satırı **Zorunlu** işaretlersen iki sınır da dahildir. Tek değeri zorunlu yapmak tam eşitlik ister. Diğer hedefler yukarıdan aşağıya öncelik sırasıyla adayları sıralar. Arama hedefleri kaydedilmez. Arşivden açtığın planın kendi hedefleri varsa gün toplamında yine onlar görünür.
4. İçerikleri kontrol edip onay kutusunu işaretle. **Alternatifleri oluştur** ile en fazla üç farklı içeriği karşılaştır. Tablo, seçili adayın her hedefe göre durumunu ve işaretli farkını gösterir. Yalnız sıralamayı etkileyen bir hedefin dışında kalmak mümkündür.
5. **Editöre uygula** ile seçimini onayla. Kilitsiz satırlar değişir. **Geri al** ve **Yinele** tüm değişikliği tek adım olarak işler. Otomatik taslak açıksa değişen taslak saklanır. Kalıcı plan için **Ayrı plan kaydet** veya geçerli bir planı güncellerken **Yeni sürüm kaydet** kullan.

Hedef, kilit veya besin seçimi değişince yeniden onay gerekir. Öğün düzenlemek, plan tarihini veya otomatik taslak seçimini değiştirmek, editörden ayrılmak veya danışan değiştirmek paneli sıfırlar. **Vazgeç** bekleyen yanıtın uygulanmasını engeller. Başlatılmış Python işlemi bitene kadar çalışabilir. [Deneme ve sınırlar](automatic-menu.md#30-aralık-2026--s17-masaüstü-günlük-önizlemesi)

Tabloda hedef aralığı, toplam ve fark yan yana görünür. Toplam ve fark için en fazla dört ondalık gösterilir. Çok küçük farklar üstel biçimde yazılır. Ayrıntı için değerin üzerine gel. Sınır denetimi ekran için yuvarlamadan önce yapılır.

### Hedef önceliği ve aday karşılaştırması

**Günlük arama hedefleri** veya haftalık aramadaki **Ortak günlük hedefler** bölümünde her satırın başında bir sıra numarası vardır. Örneğin proteine **1** verirsen protein en üste taşınır. Diğer hedeflerin kendi aralarındaki sıra korunur. **Varsayılan sıraya dön** enerji, protein, toplam KH ve yağ sırasını geri getirir. Değerler ve zorunluluk işaretleri değişmez. Sırayı değiştirince önizleme kapanır ve yeniden onay gerekir.

Zorunlu sınırların tümü geçerlidir. Kalan adaylarda ilk hedefe uzaklığı daha küçük olan öne çıkar. Aralık içindeki her değerin uzaklığı sıfırdır. İki aday eşit uzaklıktaysa sıradaki hedefe bakılır. Örneğin kurgusal protein aralığı 80–90 g olduğunda 81 ve 89 g arasında bu hedef açısından fark yoktur. Gram ile kalori farkları toplanmaz.

- **Alternatiflerin hedeflerini karşılaştır** bölümünde her satır bir günlük menüdür. Tablonun altında diğer seçeneklerin ilk alternatiften hangi ölçütte ayrıldığını görebilirsin. Hedefler eşitse karşılanan tercihler ve tekrarlar etkili olabilir.
- **Yedi günün hedeflerini karşılaştır** bölümünde her tarih kendi hedefleriyle gösterilir. Sıra yedi gün için ortaktır. Tekrar ve sabit gün koşulları nedeniyle seçilen gün, tek başına arandığında ilk sırada çıkmayabilir.

Tabloda bir satırı seçince öğün ayrıntıları ve uygulama için seçilen menü birlikte değişir. Bu işlem editöre yazmaz. Günlük aramada **Editöre uygula**, haftada **Seçilen günü uygula** ile devam edebilirsin. Öncelik sırası yalnız açık aramada kullanılır.

Bu kurgusal örnekte üç alternatif de ilk sıradaki protein aralığını karşılıyor. İkinci sıradaki enerji hedefinden uzaklıkları sırasıyla 15,68, 16,82 ve 60,68 kcal olduğu için ilk alternatif öne çıkıyor.

![Protein ilk sıradayken üç günlük alternatifin hedef, toplam ve fark tablosu](images/menu-target-priority.png)

### Öğün seçenekleri ve içerik çeşitliliği

Üçten az farklı günlük menü kaldığında bu bölüm kendiliğinden açılır. Haftada seçtiğin günün sayıları görünür. Hafta oluşturulamadıysa başlıktaki tarih, aday bulunamayan ilk gündür.

Bir **öğün seçeneği**, o öğündeki tüm satırları ve miktarlarını içerir. Örneğin bir tarifin üç porsiyon seçeneği ile bir besinin üç gramajı dokuz öğün seçeneği oluşturur. Dokuzu da uygun olsa bile aynı tarif ve besin tek içerik sayılır.

| Sütun | Nasıl okunur? |
|---|---|
| Dışlanan | En az bir dışlanmış besin içerir. Tarif malzemeleri de kontrol edilir. |
| Eksik veri | O öğün veya gün için gereken bir katkı bilinmiyor. |
| Öğün sınırı | Verileri tam, ancak öğünün zorunlu sınırlarından en az birine uymuyor. |
| Eşleşmeyen | Öğün sınırlarına uyuyor, ancak diğer öğünlerle birlikte tüm koşulları sağlayan bir gün oluşturamıyor. |
| Uygun | En az bir uygun günlük menüde yer alıyor. |

Bu beş sütunun toplamı **Toplam** değerini verir. **Farklı içerik**, uygun seçenekler arasındaki çeşitliliği gösterir. İlk üç alternatifin dışında kalan uygun günler de hesaba katılır. Her öğünün içeriği ayrı sayıldığı için bu sütunu toplayarak günlük menü sayısını bulamazsın.

Bir öğündeki tüm seçenekler dışlandıysa arama başlamaz. Yalnız **Toplam** ve **Dışlanan** görünür. Seçeneği kalmayan öğün için dışlamalara uyan başka bir besin veya tarif ekleyebilirsin.

### Günlük alternatifleri karşılaştırma

Bir gün için ikinci veya üçüncü alternatifi seçtiğinde **İlk alternatiften farklı içerikler** bölümüne bak. Her öğünde ilk menüye göre çıkan ve eklenen besinler veya tarifler listelenir. Gramaj değişiklikleri bu listeye girmez. Porsiyonları alttaki öğün kartlarından kontrol edebilirsin. Menü ancak **Editöre uygula** adımını onayladığında değişir.

**Öğünler arasında tekrar** sayısı, seçili günün kendi içindeki tekrarları gösterir. Aynı besin üç ayrı öğünde varsa iki tekrar sayılır. Aynı öğünde iki satıra bölünmüşse bir kez dikkate alınır. Tarif tek içeriktir. Tarifin içindeki malzemeler tekrar sayısına ayrı ayrı girmez. Dışlama ve tercih kontrollerinde malzemeler incelenmeye devam eder.

Günlük aramada önce tüm zorunlu koşullar uygulanır. Kalan menülerde sırasıyla hedeflere uzaklık, karşılanan tercih sayısı ve [öğün seçtiğin besinlerin tekrarları](#dışlama-ve-tercihler) dikkate alınır. Eşitlikte toplam tekrarı daha az olan gün öne çıkar. Tekrar sayısı da eşitse o öğün için önceki alternatiflerde görmediğin içerikleri en çok sunan gün seçilir. Dolayısıyla hedeflere daha yakın bir menüde tekrar görebilirsin. Haftalık tekrar sınırı ayrı çalışır.

### Günlük sodyum denemesi

Kayıtlı bir v3 danışanı aç. Günlük arama hedeflerinin altındaki **Günlük sodyum sınırını dene** seçeneğini işaretle. Bu seçenek yalnız kurgusal eğitim örneğinde kullanılır. Hastalık profili veya varsayılan sodyum sınırı atanmaz.

1. Plan tarihini ve açık vakayı kontrol et. Kurgusal sınırı mg cinsinden gir ve kaynağını yaz. **< Altında** eşitliği reddeder. **≤ En çok** eşitliği kabul eder.
2. Planın dışında kalan standart tuzu gramla belirt. Tariflerde ve besinlerde zaten sayılan tuzu yeniden ekleme. Ek tuz yoksa **0** yaz. Miktar belirsizse veya tuz ikamesi kullanılıyorsa bu denemeyi kullanma. İki sayı için de en fazla beş tam ve iki ondalık basamak girilebilir.
3. Kapsamı, dışlamaları ve beyanı kontrol et. Tüm gün için sınırı onayladıktan sonra genel arama onayını ver. Sodyum sınırı zorunludur. Enerji ve makro hedefleri önceki gibi çalışır.
4. Alternatif seçerken besinlerden gelen sodyumu, dış katkıyı ve toplamı karşılaştır. Örneğin 1.500 mg besin katkısı ve 1,25 g dış tuzla toplam 2.000 mg olur. Bu kurgusal örnek < 2.000 mg koşulunu karşılamaz, ≤ 2.000 mg koşulunu karşılar. Karar gösterimden önce verilir. Kesirli değeri görmek için miktarın üzerine gel.

Eksik sodyum verisi olan birleşim sunulmaz. Kilitli satırlar ile dış tuz sınırı tek başına ihlal ederse arama durur. Girdi değişince yeniden onay gerekir. Haftalık aramaya geçmek için denemeyi kapat. **Editöre uygula** yalnız öğünleri aktarır. Dış tuz, sınır, kaynak ve onaylar taslağa veya arşive yazılmaz. Sonradan değiştirilen plan için bu denetim kendiliğinden yenilenmez. [Kaynaklar ve hesap kapsamı](menu-sodium.md#s33--günlük-editör-denemesi)

### Tip 2 eğitim örneğinde toplam KH dağılımı

Kayıtlı bir v3 vakasıyla **Günlük menü oluştur** panelini aç. **Tip 2 eğitim örneği · Toplam KH dağılımını dene** seçeneği tek gün içindir. [Kapsam ve kaynaklar](menu-carbs.md)

1. Açık vakayı ve plan tarihini kontrol et. Günlük **Toplam KH** hedefini gramla gir ve **Zorunlu** kutusunu işaretle. Üst alanı boş bırakırsan tam eşitlik aranır. Örnek hedefler kurgusaldır.
2. Her öğün için en az bir gram sınırı yaz. Alt ve üst sınırlar dahildir. Öğün tablosu ile **Öğün sınırları** aynı değerleri gösterir. Boş bıraktığın taraf serbesttir. Sıfır girersen sınır olarak uygulanır.
3. Kaynağı kişisel bilgi eklemeden yaz. Kurgusal örneğin kapsamını, öğün sırasını, saatleri ve hedefleri doğrula. Son olarak genel arama onayını ver. Bir girdi değişirse önizleme kapanır ve yeniden onay gerekir.
4. **Alternatifleri oluştur** ile her adayın öğünlerini karşılaştır. Örneğin bir öğünde 10 g, günün tamamında 40 g toplam KH varsa o öğünün payı %25 olur. Kesirli sonucu görmek için miktarın veya payın üzerine gel. Eksik toplam KH verisi olan birleşimler elenir.

**Editöre uygula** yalnız seçilen öğünleri aktarır. Kaynak ve arama hedefleri arşive yazılmaz. Denemeyi kapatırsan günlük ve öğünlük gram sınırları aramada kalır. Gerekmeyen sınırları ayrıca temizle. [Diyabet bölümündeki karşılaştırma](diabetes.md) ayrı çalışır.

### Sodyum ve toplam KH sınırlarını birlikte deneme

Kayıtlı bir v3 eğitim vakasında önce tek günü veya haftayı seç. Tekli denemeler kapalıyken **Sodyum ve toplam KH sınırlarını birlikte dene** kutusunu işaretle. Bu deneme yalnız girilen sayısal koşulları karşılaştırır. Birlikte hastalık yönetimi veya klinik uygunluk değerlendirmesi yapmaz.

1. [Sodyum](#günlük-sodyum-denemesi) ve [toplam KH](#tip-2-eğitim-örneğinde-toplam-kh-dağılımı) alanlarını doldur. Her ikisinin de kaynağı ve kapsam beyanı gerekir. Haftalık aramada yedi günün sodyum değerlerini, günlük KH hedeflerini ve varsa tarihli öğün sınırlarını kontrol et.
2. İki formu ayrı ayrı onayla. Aynı vaka ve tarihler için birlikte denemeyi onayladıktan sonra genel arama onayını ver. Bir sınır, kaynak veya öğün seçeneği değişirse önizleme kapanır ve onayları yenilemen gerekir.
3. Aynı adayda besinlerden gelen sodyumla plan dışı katkının toplamını ve her öğünün günlük toplam KH içindeki payını incele. Birleşim bulunamazsa iki kaynağı, sodyum sınırını ve geçerli günlük ve öğünlük KH aralıklarını kontrol et. Haftada ilk başarısız tarih gösterilir. Kısmi hafta oluşturulmaz.
4. **Editöre uygula** yalnız öğünleri aktarır. Haftayı ayrıca kaydedersen günlük karşılaştırma hedefleri saklanır. Sodyum sınırları, plan dışı tuz, öğün sınırları, kaynaklar ve onaylar arşive eklenmez. Birlikte denemeyi kapatınca ortak öğün sınırları ve günlük hedefler aramada kalır.

#### Eleme nedenleri

Birlikte denemede **Eleme nedenleri** bölümünü aç. Haftada her günün sayıları ayrı bir satırdadır. Seçtiğin tarih vurgulanır. Aday bulunamazsa tablo kendiliğinden açılır ve ilk başarısız günü gösterir.

Her satırda, dışlamalardan sonra taranan her porsiyon birleşimi bir kez sayılır. Aynı menünün iki farklı gramajı iki birleşimdir. Geçenler daha sonra içeriğe göre gruplandığı için **farklı içerik** sayısı daha küçük olabilir.

| Sütun | Hangi birleşimler sayılır? |
|---|---|
| Geçen | Tüm zorunlu sınırları karşılayanlar |
| Yalnız sodyum | Sadece plan dışı katkı dahil sodyum sınırını ihlal edenler |
| Yalnız KH | Sadece günlük veya öğünlük toplam KH sınırlarını ihlal edenler |
| İkisi de | Hem sodyum hem KH sınırlarını ihlal eden ve diğer sınırları geçenler |
| Diğer | Enerji, protein veya yağ sınırlarından en az birini ihlal edenler. Sodyum veya KH ihlali de varsa birleşim yine bu sütundadır. |
| Eksik veri | Zorunlu katkılardan en az biri bilinmeyenler. Bunlar ihlal sütunlarına girmez. |

Örneğin [kurgusal denemede](automatic-menu.md#1-ocak-2027--s38-birleşik-aramada-eleme-nedenleri) 1536 birleşimin 901'i geçti. 35'i yalnız sodyum, 566'sı yalnız KH, 34'ü iki sınır nedeniyle elendi. Alttaki ayrıntılarda aynı birleşim birden fazla kuralı ihlal edebilir. Elenen birleşim sayısını bulmak için kural satırlarını toplama.

### Öğün sınırları

Her öğünün altındaki **Öğün sınırları** bölümünde enerji, protein, toplam karbonhidrat ve yağ için alt sınır, üst sınır veya ikisini birlikte yazabilirsin. Girilen her sınır zorunludur. Sınıra eşit değerler kabul edilir. Yalnız **En az** alanını doldurursan üst sınır konmaz. Yalnız **En çok** alanını doldurursan o değer üst sınır olur. Sıfır geçerli bir sınırdır. Boş alan o yönde kısıtlama getirmez.

Bu sınırlar kilitli öğünlere de uygulanır. Tek satır değiştirirken aynı öğünün kalan satırları toplama dahildir. Hazır seçenek grubunu değiştirdiğinde sınırlar o öğünde kalır. **Bu öğünün sınırlarını temizle** yalnız o öğünün sınırlarını kaldırır. Değişiklikten sonra tekrar onay gerekir. Sınırlar arşive kaydedilmez.

**Kurgusal deneme.** Başlangıçtaki üç öğün ve tüm hazır seçeneklerle **Örnek hedefleri doldur** düğmesine bas. Günlük enerjiyi 1700–1800 kcal yap ve günlük hedeflerden yalnız enerjiyi zorunlu işaretle. Ardından üç öğüne şu sınırları gir.

| Öğün | Öge | En az | En çok |
|---|---|---:|---:|
| Kahvaltı | Enerji (kcal) | 400 | 500 |
| Öğle | Protein (g) | 20 | boş |
| Akşam | Yağ (g) | boş | 25 |

Tercih veya dışlama eklemezsen 1536 birleşimden 55 tanesi tüm sınırları sağlar. Altı farklı içerik kalır. Panel en fazla üç alternatif gösterir. Seçilen alternatifte sınır yazdığın her ögenin öğün toplamı ilgili kartta görünür. Bu değerler yazılım denemesi içindir.

### Eksik verinin kaynakları

Aramada eksik veri varsa birleşim sayısının altındaki **Eksik verinin kaynakları** bölümünü aç. Uygun aday kalmadığında bölüm açık gelir. Haftalık aramada tablonun başlığında seçili gün veya aday bulunamayan ilk tarih yer alır.

- Öğün saati ve satır numarası, eksikliğin hangi seçenekte olduğunu gösterir. Besinin FDC kimliğini veya tarifin sürümünü kontrol et. Tariflerde her eksik ögenin altında katkısı bilinmeyen malzemelerin sırası ve FDC kimliği bulunur. Malzeme sırası doğrulanamıyorsa uygulama bunu belirtir.
- Sayılar dışlamalardan sonra taranan birleşimleri kapsar. Aynı satırdaki bir besinin farklı gramajları birlikte sayılır. O besinde iki öge eksikse aynı birleşim o satırda bir kez sayılır. Farklı satırlarda eksikler çakışabilir. Örneğin dokuz birleşimin altısında kahvaltıda, altısında öğle yemeğinde veri eksikse ve dördü ortaksa toplam sekiz birleşim elenir.
- Sıfır değeri hesapta kalır. Sodyum, yalnız ilgili alıştırma etkinse aranır. Kilitli bir satırda gerekli veri eksikse arama başlamadan ilk eksik katkının yeri gösterilir. Tek satır değiştirirken de satır numarası editördeki sırayı izler.

### Aday çıkmadığında

- Günlük zorunlu üst sınır, öğünlerin zorunlu alt sınırları toplamından küçükse arama başlamaz. Tüm öğünlerin üst sınırları biliniyorsa günlük alt sınır için de benzer kontrol yapılır. Kilitli öğünlerin gerçek değerleri kullanılır.
- Kahvaltıdaki hazır seçeneklerle enerji üst sınırına deneme için 20 kcal yazarsan mevcut seçenekler 384,58–545,72 kcal arasında kalır. Panel karşılanamayan sınırı gösterir. Başka bir seçeneğin miktarını veya sınırını kendiliğinden değiştirmez.
- En düşük ve en yüksek değerler, dışlamalardan sonra her öge için ayrı hesaplanır. Ara değerler veya farklı ögelerin uçları aynı menüde bulunmayabilir. Tek başına aralığın dışında kalan sınır yoksa ihlal ve eksik veri sayılarını incele. Bir birleşim birkaç sınırı aynı anda aşabilir.
- Örneğin iki miktar 57 ve 85,5 kcal veriyorsa 60–61 kcal aralığına hiçbiri girmez. Panel aralığın altında ve üstünde kalan birleşimleri ayrı sayar. Her zorunlu aralığı karşılayan en az bir birleşim varsa ancak hepsini birlikte sağlayan bir gün yoksa bunu ayrıca bildirir. Bu iki açıklama yalnız verileri tam olan birleşimleri kapsar.

#### Birleşimler nerede elendi?

Günlük aramada aday bulunamazsa veya haftanın bir günü oluşturulamazsa bu bölümü aç. Haftada ilk başarısız tarih gösterilir. Dışlama bir öğünü tamamen boşalttığında arama başlamaz. Bu durumda **seçeneklerini aç** düğmesiyle o öğünün besin ve gramlarına dönebilirsin.

Taranan her birleşim aşağıdaki sırayla ilk takıldığı adımda bir kez sayılır.

1. **Eksik veri** grubunda en az bir zorunlu öge bilinmiyor. Eksik katkının hangi besinden veya tariften geldiğini aşağıdaki kaynak tablosunda bulabilirsin.
2. **Öğün sınırları** grubunda veriler tam, ancak en az bir öğün kendi sınırını kaçırıyor. Öğün adına tıkla. Aynı sınırları kaçıran seçenekler için örnek bir porsiyon, net gramlar ve o örneğin miktarları gösterilir. Tek koşulda sınıra en yakın örneği, birden fazla koşulda ilk örneği görürsün. Buradaki sayı öğün seçeneklerini sayar. Bir öğün seçeneği çok sayıda günlük birleşime girebilir.
3. **Günlük sınırlar** grubunda bütün öğünler kendi koşullarını karşılıyor. Aynı günlük koşulları kaçıran birleşimler birlikte sayılır. Gösterilen en düşük ve en yüksek miktarlar yalnız o gruba aittir. Farklı ögelerin uç değerleri aynı günde görülmeyebilir.

En sık görülen üç öğün grubunu ve beş günlük grubu ayrı ayrı inceleyebilirsin. Diğer grupların sayıları ayrıca verilir. Bağlantılar koşulun girildiği alana götürür. Tarihe özel hedef varsa ilgili tarih açılır. Günlük tek değer için alt ve üst sınır aynı girişe döner. Besinlerden sodyum satırı plan dışı tuz düşüldükten sonra kalan sınırı gösterir. Bağlantı toplam sodyum beyanını açar. Bir alanı incelemek onayı korur. Değer değişince önceki sonuç kapanır ve yeniden onay gerekir.

![1.536 birleşimin kahvaltı ve günlük hedeflere göre ayrılması](images/menu-elimination.png)

[Bu kurgusal örnekte](automatic-menu.md#2-ocak-2027--s62s65-aday-bulunamadığında-öğün-ve-gün-denetimi) kahvaltıda altı seçenek 450 kcal sınırını aştı. Her biri sekiz öğle ve 24 akşam seçeneğiyle eşleştiği için öğün aşamasında 6 × 8 × 24 = 1.152 birleşim elendi. Kalan 384 birleşimin 146'sı hem enerji hem protein alt sınırını kaçırdı.

#### Tek sınırda elenen birleşimler

Arama tamamlandığında uygun aday yoksa bu tabloyu incele. Her satır, başka hiçbir sınırı ihlal etmeyen ve verileri tam olan birleşimleri sayar. Haftalık aramada başlıktaki tarih ilk başarısız gündür. **En yakın miktar** yalnız o satırdaki birleşimler arasında gözlenen değerdir. Uygulama hedefleri değiştirmez ve elenen menüleri editöre aktarmaz.

Örneğin 60–61 kcal istenen bir öğünde yalnız 57 ve 85,5 kcal seçenekleri varsa ve diğer koşullar sağlanıyorsa iki satır görürsün. Alt sınır için en yakın miktar 57 kcal, üst sınır için 85,5 kcal olur. Sodyum satırı plan dışı katkı düşüldükten sonra besinlere kalan sınırı gösterir. İşaret < ise sınıra eşit bir değer de elenir.

Günlük ve öğünlük KH sınırlarının ikisini birden ihlal eden birleşim, [öge özetinde](#eleme-nedenleri) yalnız KH grubunda olabilir. Bu tabloda iki ayrı sınır ihlali sayıldığından çoklu ihlallere girer. Bütün birleşimlerde veri eksikse tek sınır yorumu yapılmaz.

### Dört zorunlu aralıkla deneme

Boş bir örnek günde Kahvaltı, Öğle ve Akşam için başlangıç seçeneklerini koru. **Örnek hedefleri doldur** düğmesine bas. Enerjiyi 1700–1800 kcal olarak değiştir. Protein 80–90 g, toplam karbonhidrat 220–225 g, yağ 55–60 g kalsın. Dört satırda da **Zorunlu** kutusunu işaretle. Tercih ve dışlama listelerini boş bırak. Bu sayılar yazılımı denemek için seçildi.

USDA SR Legacy 2018-04 ile 1536 birleşimden dördü tüm aralıkları sağladı. Gram farkları birleştirilince iki ayrı içerik kaldı. Aynı seçeneklerle aşağıdaki toplamları karşılaştırabilirsin.

| Alternatif | Enerji (kcal) | Protein (g) | Toplam KH (g) | Yağ (g) |
|---|---:|---:|---:|---:|
| 1 | 1731,32 | 86,543 | 223,9786 | 57,392 |
| 2 | 1734,32 | 86,773 | 224,2386 | 57,482 |

### Türk mutfağından esinlenen öğün şablonları

**Menü editörü → Günlük menü oluştur → Öğünler ve izinli miktarlar** bölümünde öğünün yanındaki listeden bir şablon seç. **Besin ve gramları seç** bölümünü açıp her grup için kullanmak istediğin miktarları işaretle. Bir grubun seçenekleri arasından yalnız biri kullanılır.

| Şablon | Birlikte kullanılan gruplar | Miktar birleşimi |
|---|---|---:|
| Tahinli kahvaltı | Tahin, bal veya kuru incir, tam buğday ekmeği, süt veya yoğurt | 8 |
| Bulgur salatası | Nohut veya mercimek, bulgur, tatlı kırmızı biber, maydanoz, limon suyu ve zeytinyağı | 4 |
| Balık ve roka | Alabalık veya levrek, patates, roka, soğan, limon suyu ve zeytinyağı | 8 |
| Meyve ve kuruyemiş | Armut, portakal veya kuru incir ile badem veya fındık | 6 |
| Yoğurtlu salata | Yoğurt, salatalık veya havuç, sarımsak, dereotu veya nane | 4 |

Her malzeme editöre ayrı satır olarak gelir. Miktarlar kurgusal net gramlardır. Bulgur, bakliyat, balık ve patates için pişmiş ağırlık kullanılır. Levrek kaydı birden fazla türü kapsar. Yerel ürünle eşleşmeyi ve hazırlama biçimini FDC numarası üzerinden kontrol et. Şablonlar kayıtlı tarif oluşturmaz.

### Katalogdan öğün kurma

**Kendi gruplarım** ile başla. İlk gruba iki çorba eklediğinde birini seçer. Çorbanın yanında ekmek de bulunacaksa **Yeni grup ekle** ile ikinci grubu oluşturup ekmeği oraya ekle. Mevcut şablonda bir grubun hazır seçeneklerini kaldırıp o gruba kendi seçeneklerini de ekleyebilirsin. Her grupta en az bir miktar kalmalı. Aynı grupta aynı besin ve miktarı iki kez ekleme.

Besinleri FDC numarası, özgün ad veya mevcut Türkçe arama önerileriyle, tarifleri kaydedilmiş adlarıyla ara. FDC kimliğini ve hazırlama biçimini kontrol et. Tarifin malzeme listesi tüm tarife aittir. Pişirme kaybı katsayısı uygulanmaz. Kayıtlı son ağırlık ile porsiyon sayısı kullanılır.

| Arama örneği | Miktar / alt | Üst | Adım | Denenen |
|---|---:|---:|---:|---|
| Tek besin, g | 80 | boş | boş | 80 g |
| Besin veya bitmiş tarif, g | 100 | 150 | 25 | 100, 125, 150 g |
| 32 g ekmek dilimi, ölçü katı | 1 | 2 | 0,5 | 32, 48, 64 g |
| 1650 g ve 6 porsiyonluk ders tarifi, porsiyon | 0,5 | 1,5 | 0,5 | 137,5, 275, 412,5 g |

Aralıktaki son adım tam üst sınıra ulaşmalı. Porsiyonun gram karşılığı dört ondalıkla tam yazılamıyorsa **Net gram** seç ve istediğin miktarı kendin gir. En fazla 25.000 günlük birleşim değerlendirilir. Bu sayı dışlamalar uygulanmadan önce kontrol edilir.

**Tek satırı değiştir** ile önce değiştireceğin satırı seç. O satır için bir veya daha çok katalog seçeneği ekle. Aynı öğünün diğer satırları korunur. Günün geri kalanını sabit tutmak için diğer öğünleri kilitli bırak. Uygulamadan önce eski ve yeni miktarları, tüm günün toplamlarını ve hedef farklarını kontrol et.

### Kayıtlı ölçü kullanma

**Katalogdan seçenek ekle** ile bir besin seç. O besine bağlı ölçü varsa **Kayıtlı ölçü** listesinden etiketi, gramı ve kaynağı kontrol et. Kişisel ölçüler kullanıcı tarafından girilir. USDA ölçüleri kendi katalog kayıtlarına aittir. Ölçü yoksa net gram gir. Panel kendiliğinden ölçü eklemez.

Katsayı etiketin tamamı için geçerlidir. Örneğin **2 parça** olarak girilmiş 40 g ölçünün 1,5 katı 60 g eder. Etiketteki 2 ile ayrıca çarpılmaz. Birim değişince miktar, üst sınır ve adım temizlenir. Önizleme seçilen katsayıyı ve gramı birlikte gösterir. Editöre ve arşive net gram aktarılır. Ölçü sonradan değişirse daha önce kaydedilen gramlar korunur.

**Deneme.** Ölçüleri yüklenmiş USDA SR Legacy kataloğunda 172688 numaralı ekmek için 91108 numaralı dilimi seç. Miktara 1,5 gir. Önizlemede 48 g görmelisin. Tariflerde kendi son ağırlığı ve porsiyon sayısı kullanılır.

### Dışlama ve tercihler

**Bu günün dışında bırak** seçilen FDC numarasını doğrudan veya tarif içinde taşıyan öğün seçeneklerini eler. Sabit bir satırda çakışma varsa arama durur. Rapor, elenen öğün seçeneklerinin sayısını ve ilgili satırları gösterir.

**Eşitlikte tercih et** bölümünde besini adıyla veya FDC numarasıyla ara. Besini ekledikten sonra **Herhangi bir öğün** seçimini koruyabilir veya saat ve ada göre bir öğün seçebilirsin. Tercih tek başına menüye besin eklemez. Besinin o öğündeki seçeneklerde veya tariflerden birinde bulunması gerekir.

- Örneğin FDC 171477 için akşamı seçtiğinde tavuk yalnız öğle yemeğindeyse tercih karşılanmaz. Akşamda da varsa tercih bir kez karşılanır.
- Hedeflere uzaklıklar eşitse daha çok farklı tercihi karşılayan gün öne çıkar. Eşitlik sürerse öğün belirttiğin besinlerin daha az tekrarlandığı gün önce gelir. Aynı besin bir öğünde hem tarifte hem ayrı satırda bulunsa da o öğün bir kez sayılır.
- **Karşılanan tercihler** bölümünde seçili menüde istenen ve gerçekleşen öğünleri karşılaştır. Haftada tercih yedi gün için ortaktır. Sonuç seçtiğin tarihe aittir. Haftalık tekrar sınırı ve diğer zorunlu koşullar önceliklidir.
- Tercihi değiştirmek önizlemeyi ve onayı temizler. Bir besini listeden kaldırıp yeniden eklersen **Herhangi bir öğün** seçili gelir.

Bu listeler yalnız açık arama içindir. Kayıtla birlikte saklanmaz. Bir FDC numarası aynı türdeki tüm besinleri temsil etmez. Özellikle alerji, intolerans ve çapraz temas için ayrı inceleme gerekir.

## Haftalık menü oluşturma

1. **Menü editörü → Günlük menü oluştur** panelinde **Haftalık menü oluştur** kutusunu işaretle. Hafta başlangıcını ve tekrarı denetlenecek öğünü seç. İlk denemede üç varsayılan öğünü, akşam denetimini ve örnek hedefleri kullanabilirsin.
2. **Haftalık tekrar üst sınırı** ile denetlenen öğünün ilk satırındaki her besin veya tarifin en fazla kaç gün görüneceğini seç. Sınır 1–4 gündür. Varsayılan 4 gündür. Aynı besin veya tarif bu satırda iki gün üst üste gelemez. Gramaj değişikliği farklı içerik sayılmaz.
3. **Ortak günlük hedefler** alanını doldur. **Tarihe özel hedefler** altında günü ve o gün değişecek ögeleri seç. Her biri için değer veya aralık girip zorunluluğunu belirle. İşareti kaldırınca ortak ayara dönersin. Hafta başlangıcını değiştirirsen yalnız yeni aralığa giren tarihler kullanılır. Tüm özel hedefleri temizleme düğmesi aralık dışındakileri de siler.
4. Girdileri gözden geçirip **Haftayı oluştur** düğmesine bas. Saatler, seçenekler, kilitler, dışlamalar, tercihler ve temel öğün sınırları ortaktır. Tip 2 eğitim örneğinde tarihli ek KH sınırları da uygulanır. Her gün kendi zorunlu sınırlarını sağlamalıdır. Bir gün için uygun aday yoksa ilk başarısız tarihin sonuçları görünür. Hafta oluşursa bir tarihi seçerek o günün birleşim sayılarını, öğünlerini, hedeflerini ve toplamlarını incele. **Yalnız bu günü yenile** diğer altı günü korur. Seçilen gün için uygun başka içerik bulunamazsa ilk seçim korunur.
5. Birden fazla günü değiştirmek için koruyacağın her tarihi seçip **Bu günü sabit tut** kutusunu işaretle. **Serbest günleri yenile** düğmesindeki sayı kaç günün değişeceğini gösterir. Yedi gün de sabitse önce en az birini serbest bırak. Sabit bir günü tek başına yenilemek için de işareti kaldır.
6. **Haftalık alışveriş listesi** yedi günün toplamını gösterir. Malzemeyi açarak tam gram miktarını ve her katkının tarihini, öğününü, satırını ve varsa tarif sürümünü gör. Kesirler tam miktarı, ≈ yaklaşık gösterimi belirtir. 0,01 g altındaki pozitif toplamlar ayrı gösterilir. Pişmiş gıdanın gramı doğrudan çiğ satın alma miktarı olarak kullanılamaz.
7. Haftanın tamamını saklamak istiyorsan önce [haftayı kaydet](#haftayı-kaydetme-ve-yeniden-açma). **Seçilen günü uygula** onayından sonra editör o günün tarihini ve kilitsiz satırlarını alır. **Geri al** ve **Yinele** tarihi ve satırları birlikte değiştirir. Otomatik taslak açıksa seçilen günün taslağı saklanır. Uygulama haftalık önizlemeyi kapatır.

Toplu yenilemede her serbest tarihin içeriği değişir. Bir menü başka bir tarihe taşınabilir. Hedefler kendi tarihinde kalır. Tüm serbest günler birlikte değişemiyorsa mevcut hafta ve alışveriş listesi korunur. Örneğin yalnız salı günü için tek uygun içerik varsa salıyı sabitleyip diğer altı günü yenilemeyi dene.

Yenileme sürerken **Vazgeç** düğmesi bekleyen yanıtı yok sayar. Seçtiğin tarih, sabit günler ve önceki liste ekranda kalır. **Önizlemeyi kapat** veya arama ayarlarında değişiklik yapmak sabit günleri ve onayı temizler. Sabitleme yalnız o önizleme için geçerlidir.

Bu akışta hastalık profili atanmaz. Çiğ alım ve paket hesabı için [ölçüm girmen](#çiğ-alım-ve-paket-hesabı) gerekir. [Python haftalık denemesi](automatic-menu.md#30-aralık-2026--s14s16-haftalık-deneme) ayrı kurgusal girdilerle çalışır.

### Haftalık KH dağılımı ve tarihli öğün sınırları

Kayıtlı v3 vakasıyla haftalık aramada **Tip 2 eğitim örneği · Haftalık KH dağılımını dene** kutusunu işaretle. [Kurgusal kapsam](menu-carbs.md#s36--yedi-günlük-kurgusal-deneme) yedi günün her biri için geçerlidir. Sodyum denemesini ayrıca kullanabilirsin.

1. **Ortak günlük hedefler** altında **Toplam KH** satırını doldur ve zorunlu işaretle. Farklı günlerde **Tarihe özel hedefler** bölümünü kullan. Tarihli günlük KH hedefi o gün ortak günlük hedefin yerini alır. Her tarihte geçerli hedef zorunlu olmalıdır.
2. Her öğün için gram cinsinden en az bir alt veya üst sınır gir. **Ek KH sınırı için tarih** seçimi yukarıdaki tarih seçimiyle birlikte değişir. Bu alandaki sınırlar ortak öğün aralığını yalnızca daraltabilir. Örneğin ortak 8–15 g ve tarihli 10–20 g aralığıyla o gün 10–15 g uygulanır. Boş taraf serbesttir, sıfır geçerli bir sınırdır.
3. Ortak kaynağı ve gerekiyorsa seçili güne özel kaynağı gir. Özel kaynak boşsa ortak kaynak kullanılır. Kişisel bilgi yazma. Yedi günlük tabloyu, öğünleri ve kapsamı kontrol edip onayla. Bir gün karşılanamıyorsa tarihi ve gerekçeyi incele. Haftalık ortalamaya göre kabul yapılmaz.
4. **Yedi günün KH dağılımını karşılaştır** bölümünde bir öğün seç. Uygulanan sınır, öğün ve gün toplamı ile o öğünün günlük payını her tarih için görebilirsin. Yenilemeden sonra **Son yenilemeyi karşılaştır** bölümünde değişen günlerin önceki ve yeni paylarını incele.

Hafta başlangıcını değiştirmek veya denemeyi kapatmak ek öğün sınırlarını, kaynakları ve onayları temizler. Ortak öğün sınırları ve günlük hedefler aramada kalır. **Yedi günü kaydet** günlük karşılaştırma hedeflerini planlarla birlikte saklar. Profil beyanı, kaynaklar ve öğün sınırları arşiv veya çıktıya aktarılmaz. **Seçilen günü uygula** editöre yalnız ilgili tarihi ve öğünleri taşır.

### Haftada günlük sodyum sınırları

Kayıtlı v3 vakasının haftalık aramasında **Yedi günün sodyum sınırlarını dene** seçeneğini aç. [Günlük denemenin](#günlük-sodyum-denemesi) kapsamı, birimleri ve kaynak koşulları her tarih için geçerlidir.

1. Yedi tarihin her biri için karşılaştırma işaretini, sodyum üst sınırını (mg), plan dışı standart tuzu (g) ve kurgusal sınırın kaynağını gir. **İlk günü boş günlere kopyala** yalnız hiçbir alanı doldurulmamış tarihleri değiştirir. Miktarı bilinmeyen tuzu sıfır olarak girme.
2. Her satırı kontrol et ve yedi günü birlikte onayla. Herhangi bir girdi değişince yeniden onay gerekir. Hafta başlangıcını değiştirmek tüm sodyum beyanlarını temizler. Günlük ve haftalık arama arasında geçiş için önce denemeyi kapat.
3. **Haftayı oluştur** düğmesine bas. Bir gün için aday yoksa ilk başarısız tarihi incele. Haftalık ortalama kullanılmaz. Yedi gün ayrı ayrı mümkün olsa da içerik ve tekrar kuralları haftanın kurulmasını engelleyebilir.
4. Bir tarih seçerek kaynağı, besin katkısını, dış katkıyı ve toplamı kontrol et. **Yedi günün sodyum toplamları** tablosu tüm tarihleri birlikte gösterir. Yenileme karşılaştırmasında değişen günlerin dış katkı dahil toplamları da görünür.

Plan dışı tuz alışveriş listesine eklenmez. Sodyum beyanı ve dış katkı yalnız arama sırasında kullanılır. Haftayı kaydettiğinde arşiv ve çıktılar bu denetimi içermez. Editöre aktarılan öğünler sonradan değişirse sınırı tekrar denetlemek için yeni bir arama gerekir.

### Menü seçim gerekçeleri

Önizlemede bir alternatif veya tarih seçip **Menü seçim gerekçeleri** bölümünü aç. **Bu günün alternatiflerini incele** ekranında her önerinin kendi **Önerilen değişimin gerekçeleri** bölümü vardır. İncelemek için seçeneği haftaya eklemen gerekmez.

- **Hedef aralığına uzaklık** tablosu girdiğin öncelik sırasını izler. Aralık içindeki değerlerin uzaklığı sıfırdır. Zorunlu günlük hedefler arama sırasında sağlanır. Sıralama hedefinde aralık dışında kalan bir aday da listelenebilir.
- İlk adaydan farklı bir aday seçtiğinde iki adayın uzaklıklarını ve ilk belirleyici farkı görürsün. Haftada karşılaştırma aynı tarihin ilk adayıyla yapılır. Yedi günün birlikte seçilmesi için içerik ve tekrar koşulları da geçerlidir.
- **Karşılanan sınırlar** her zorunlu alt ve üst sınırı ayrı gösterir. Örneğin 35–45 g aralığında 40 g için hedefe uzaklık sıfır, iki uca uzaklık 5'er gramdır. Öğün payı o menünün günlük toplam KH miktarına göre hesaplanır. Sodyum miktarı plan dışı katkıyı içerir.

![Kurgusal bir günlük menüde hedefler, sodyum toplamı ve üç öğünün KH payları](images/menu-review.png)

Ortak aday bulunamadığında **Çelişen sodyum ve KH sınırlarını incele** bölümünü aç. Bu bölüm, diğer zorunlu sınırları sağlayan tam verili birleşimler arasında iki koşul da ayrı ayrı karşılanabiliyorsa görünür. Her satır farklı bir birleşim grubuna aittir. En yakın miktarlar birleştirilerek yeni bir menü oluşturulamaz. Aynı sayı açık sınırda elenirken kapalı sınırda geçebilir.

![İki seçenekten biri KH alt sınırına ulaşamıyor, diğeri açık sodyum sınırına eşit](images/menu-conflict.png)

**Birlikte ihlal edilen toplam KH sınırları** tablosunda aynı satırdaki koşulların tümünü kaçıran birleşimlerin sayısını görürsün. Bu birleşimler sodyum ve diğer zorunlu koşulları karşılar. Her birleşim bir kez sayılır. Beşten fazla grup varsa en sık görülen beş grup ve geri kalan birleşimlerin toplam sayısı gösterilir. Haftalık aramada tablo yalnızca aday bulunamayan ilk güne aittir.

[Üç öğünlü örnekte](menu-carbs.md#tekrar-hesaplanabilir-deneme) öğle porsiyonu 40 g olduğunda öğünde 4 g ve gün içinde 34 g toplam KH vardır. İki alt sınır da kaçırılır. Porsiyon 75 g olduğunda öğünde 7,5 g ve gün içinde 37,5 g toplam KH vardır. Yalnız öğün alt sınırı kaçırıldığı için bu birleşim ilk tabloda görünür.

![Kurgusal örnekte tek sınır ihlalleri ile günlük ve öğünlük KH sınırlarının birlikte ihlali](images/menu-kh-overlap.png)

Bu [kurgusal örneklerin hesaplarını](menu-carbs.md#birleşik-denetim-örnekleri) ayrıca inceleyebilirsin. Açıklamalar arama önizlemesine aittir. Hedefleri değiştirmek yeniden onay gerektirir. Kaynak beyanları ve seçim gerekçeleri plan arşivine veya PDF'ye yazılmaz.

### Çiğ alım ve paket hesabı

1. Haftalık önizlemede veya arşivden açtığın haftada **Haftalık alışveriş listesi** bölümünü genişlet. Malzemeyi seçip FDC numarasını, kaynağı ve hazırlama biçimini kontrol et. **Satın alma hesabı** bölümünü aç.
2. Aynı örneğin satın alındığı biçimdeki çiğ ağırlığını ve işlemden sonra elde edilen yenebilir net ağırlığını gramla gir. Hazırlama biçimi listedekiyle eşleşmeli. Ölçüm bilinmiyorsa alanları boş bırak. Kendiliğinden bir dönüşüm uygulanmaz.
3. Paket sayısı için istersen ambalaj hariç bir paketteki çiğ ürün miktarını gramla ekle. Tüm gram alanlarında pozitif sayı kullan. Virgül veya noktadan sonra en fazla dört basamak girebilirsin.
4. **Ölçüm dayanağı** alanında örneğin hangi tartıma ve varsa hangi ürün etiketine dayandığını belirt. Kişisel bilgi yazma. **Alım miktarını hesapla** düğmesine bas. Uygulama ölçümün doğruluğunu bağımsız olarak sınamaz.

Kurgusal bir örnekte 100 g çiğ üründen 80 g hazır ürün elde ediliyorsa, haftalık 560 g hazır miktar için 560 × 100 / 80 = 700 g çiğ ürün gerekir. Paket başına 250 g girildiğinde sonuç 3 pakettir. Paket adedi hesaplanırken haftalık toplam kullanılır. Yuvarlama en son yapılır. Ölçüm, planın besin değerlerini ve net gramlarını değiştirmez.

Alanları düzenlemek veya **Ölçümü temizle** düğmesine basmak o malzemenin sonucunu kaldırır. Hafta yenilendiğinde, geri alındığında, yinelendiğinde veya başka bir hafta açıldığında ölçümler temizlenir. Ölçümler haftayla birlikte kaydedilmez. PDF için arşivde haftayı açıp ölçümleri orada gir. Hesapların bitmesini bekleyip **Haftalık çıktı önizlemesi → Alışveriş listesi** yolunu izle.

### Paket fiyatı ve haftalık maliyet

**Satın alma hesabı** içinde paket gramını girip **Paket fiyatı ekle** seçeneğini işaretle. Bir paketin TL fiyatını, fiyatın tarihini, bölgesini ve kaynağını yaz. **Alım miktarını hesapla** düğmesine bas. Fiyat için en fazla dokuz tam ve iki ondalık basamak kullan. Ondalık ayırıcı olarak nokta veya virgül kabul edilir. Binlik ayırıcı kullanma. Fiyat bilinmiyorsa seçeneği boş bırak. Sıfır girmek ürünün ücretsiz olduğunu belirtir.

Yukarıdaki örnekte paket fiyatı 12,05 TL ise üç paket 36,15 TL tutar. Tüm malzemeler için fiyat hesabı tamamlandığında **Haftalık toplam** görünür. Eksik fiyat varsa **Bilinen ara toplam** yalnız fiyatlandırılmış satırları içerir. Hiç fiyat yoksa tutar gösterilmez. Bölge ve tarihleri farklı fiyatlar birlikte toplanabilir. Karşılaştırmadan önce kaynakları denetle. Uygulama fiyatları araştırmaz, güncellemez veya menüyü bütçeye göre değiştirmez.

Bir malzemenin ölçümünü veya fiyat bilgisini değiştirdiğinde o satır yeniden hesaplanana kadar toplamdan çıkar. Fiyatlar da ölçümler gibi yalnız açık listede tutulur. Arşivdeki alışveriş çıktısı, önizleme açıldığı sırada tamamlanmış hesapları fiyat kaynaklarıyla birlikte gösterir. Yedi günlük plan sayfalarında fiyat yer almaz.

### Haftalık bütçeyle karşılaştırma

**Haftalık alışveriş listesi** bölümünde **Haftalık bütçe (TL, isteğe bağlı)** alanına yedi gün için ayırdığın tutarı yaz. Paket fiyatıyla aynı sayı biçimini kullan. Boş alan karşılaştırmayı kapatır. Sıfır girdiğinde bütçe 0,00 TL kabul edilir. **Bütçeyi temizle** düğmesi ölçümleri ve fiyatları korur.

| Kurgusal örnek | Gösterilen sonuç |
|---|---|
| Bütçe 40 TL, tüm fiyatlar biliniyor, toplam 36,15 TL | 3,85 TL kaldı |
| Bütçe ve tam toplam 36,15 TL | Toplam bütçeye eşit |
| Bütçe 36,14 TL, tam toplam 36,15 TL | Bütçe 0,01 TL aşıldı |
| Bütçe 40 TL, ara toplam 36,15 TL, eksik fiyat var | Bütçeye uygunluk doğrulanamadı |
| Bütçe 36,14 TL, ara toplam 36,15 TL, eksik fiyat var | Bütçe en az 0,01 TL aşıldı |

Bütçe girdiğinde fiyatı eksik malzemeleri listede görebilirsin. Bir fiyat değiştiğinde karşılaştırma da güncellenir. Bütçe menü oluşturmayı, uygulamayı veya kaydetmeyi sınırlamaz. Yalnız açık liste için geçerlidir. Hafta değiştiğinde temizlenir. Çıktıda görmek için arşivden haftayı aç, fiyatları ve bütçeyi orada gir. **Haftalık çıktı önizlemesi → Alışveriş listesi** yolunu izle. Bütçe günlük plan sayfalarında yer almaz.

### Hafta oluşmadığında veya yenilenemediğinde

Tek bir günde uygun aday yoksa önce o tarihin hedeflerini, öğün sınırlarını ve elenen seçenekleri incele. Her gün için aday bulunsa da yedi farklı içerik aynı haftaya yerleşemeyebilir. Uyarıda **Hafta geneli** veya birlikte kontrol edilen tarihler ve tekrar denetimi için seçtiğin öğün görünür.

![Üç akşam seçeneğinin ikişer günlük sınırla altı günü karşılayabildiği örnek](images/week-conflict.png)

**İlk satır** tablosunu okurken önce besin veya tarifin hangi tarihlerde bulunduğuna bak. **İçerik** o satırla başlayan farklı günlük menülerin sayısıdır. **En çok** sütununda aynı seçeneğin kaç gün kullanılabileceğine ilişkin üst sınır görünür. Dört farklı içerikte alabalık olsa bile haftalık sınır iki günse alabalık en çok iki gün kullanılabilir. İki seçenek aynı tarihe denk gelebilir. Sütunu toplamak tek başına haftanın kurulabildiğini göstermez.

**Günlük içerik sayıları** bölümünde bir tarihi seçerek o tarihin hedeflerini aç. Diğer düğmelerle tekrar denetiminin yapıldığı öğüne, tekrar sınırına veya ilgili öğünün seçeneklerine dön. Bu bağlantılar ayarları ve onayları korur. Bir koşulu değiştirirsen yeniden kontrol edip onayla.

Yenilemede korunacak günlerde yalnız mevcut içerik, değişecek günlerde mevcut içerik dışındaki seçenekler sayılır. Bir günün yeni içerik sayısı sıfırsa **gününü haftada aç** düğmesi o günü seçer. Tarihi korumak istersen **Bu günü sabit tut** kutusunu kendin işaretle. Ardından diğer serbest günleri yenileyebilirsin.

| Uyarıdaki durum | Neyi kontrol edebilirsin? |
|---|---|
| İki tarih için tek içerik var | İki günün özel hedeflerini ve izinli seçenekleri karşılaştır. Aynı menünün farklı gramajları tek içerik sayılır. |
| Tekrar üst sınırıyla yedi günün en fazla altısı karşılanabilir | Örneğin akşamın ilk satırında üç seçenek varsa ve her biri en çok iki gün kullanılabiliyorsa en fazla altı gün doldurulabilir. İlk satırdaki besin ve tarif seçeneklerini incele. |
| Art arda tekrar engellenemiyor | Belirtilen tarihlerde ilk satırda hangi besin veya tariflerin kullanılabildiğine bak. Haftalık üst sınırı artırmak, üst üste iki gün aynı seçeneği kullanmaya izin vermez. |
| Bir tarihi yenilemek için başka içerik yok | O tarihi sabit tutup diğer serbest günleri yenilemeyi deneyebilirsin. Tek gün yenilemede diğer altı tarih zaten korunur. |

Uygulama doğrulayabildiği bir engeli gösterir. Birden fazla engel olabilir. Tek neden belirlenemezse koşulların birlikte sağlanamadığını bildirir. Süre dolduysa arama tamamlanmamıştır. Uygulama hiçbir sınırı kendiliğinden değiştirmez. Yenilemede uygun başka seçim bulunamazsa hafta, alışveriş listesi ve son geri alma adımı korunur.

### Tek gün için alternatif seçme

Haftayı oluşturduktan sonra değiştirmek istediğin tarihi seç. **Bu günün alternatiflerini incele** diğer altı günü koruyarak kullanılabilecek içerikleri arar. Sabit bir günü değiştirmek için önce **Bu günü sabit tut** işaretini kaldır.

1. Uygun alternatiflerin sayısını ve ilk üç seçeneği incele. **Günlük sıra**, seçeneğin o tarihteki bütün geçerli günlük içerikler arasındaki yeridir. Haftadaki diğer günler bazı içerikleri engellediği için ilk uygun seçenek günlük sıralamada daha geride olabilir.
2. Seçenekler arasında geçiş yaparak değişecek besinleri, tarifleri ve gramları karşılaştır. **Fark** sütunda görünen seçeneğin o tarihteki hedefe göre farkıdır. Mevcut menüyle arasındaki değişimi görmek için iki toplamı karşılaştır. Sodyum veya toplam KH denemesi açıksa ilgili ek satırlar da gösterilir.
3. **Bu seçeneği haftaya al** ile seçtiğin gün ve alışveriş listesini güncelle. **Seçenekleri kapat** haftayı olduğu gibi bırakır. **Yalnız bu günü yenile** ilk uygun seçeneği doğrudan kullanmaya devam eder.

Mevcut menü sayımın dışındadır. Her farklı günlük içerik ilk karşılaştığı engelde bir kez sayılır. Önce başka bir günde aynı içerik olup olmadığı, sonra seçilen öğünün ilk satırının önceki veya sonraki günde tekrarı, en son haftalık tekrar sınırı kontrol edilir. Örneğin aşağıdaki 12 içerikten biri mevcut menüdür. Altısı başka günlerdedir, ikisi komşu gün tekrarına takılır ve üçü seçilebilir.

![Kurgusal haftada 7 Ocak için üç seçenek, değişen öğün satırları ve hedef farkları](images/week-day-options.png)

### Bir gün tek başına değişemiyorsa

**Bu günün alternatiflerini incele → Hangi günler engel oluyor?** yolunu izle. Üstteki sayımda her içerik yalnız ilk engelinde sayılır. Tabloda aynı içerik için birden fazla engel görebilirsin. Örneğin 2 Ocak için önerilen bir içerik hem 5 Ocak'ta kullanılmış hem de ilk satırındaki alabalık 3 Ocak'ta yer almış olabilir.

**Örnekte değişenler** grubun günlük sıralamada en önde gelen örneğini açar. Mevcut güne göre besini veya tarifi değişen satırlar, yeni net gramlarıyla gösterilir. Yalnız miktarı değişen satırlar bu özette yer almaz. Sabit tarihler ayrıca işaretlenir.

![2 Ocak için günlük içerik ve komşu gün engelleri](images/week-blocked.png)

Tek günlük uygun seçenek sayısı sıfırsa uygulama diğer serbest tarihlerle karşılıklı içerik değişimini de kontrol eder. İki içerik de gideceği tarihin koşullarını karşılamalıdır. İlk satırlar değiştiğinde haftalık sınır ve komşu günler tekrar kontrol edilir. Bu arama mevcut iki içeriği kullanır. Daha geniş bir değişiklik için **Serbest günleri yenile** seçeneği ayrı çalışır.

1. **İki günün içeriğini değiştir** bölümünde bir tarih seç. Seçilen günün günlük sırasına göre ilk üç uygun tarih gösterilir. İki günün hedefleri kendi tarihlerinde kalır. Yeni gramlar her tarihin kendi adaylarından gelir.
2. Her tarihin değişen satırlarını ve toplamlarını incele. **Haftalık alışverişe etkisi** iki değişikliği birlikte hesaplar. Aynı besinler hafta içinde yer değiştirse bile toplam miktarlar değişebilir.
3. **İki günü haftada değiştir** ile iki tarihi birlikte önizlemeye al. Diğer beş gün korunur. **Seçenekleri kapat** ile seçim yapmadan dönebilirsin. **Yalnız bu günü yenile** iki günü değiştirmez.
4. **Son yenilemeyi geri al** ve **Yenilemeyi yinele** iki tarihe birlikte uygulanır. Tarihlerden birini sonradan sabitlediysen önce o günü serbest bırak. Arşive kayıt ayrı bir işlemdir.

![2 Ocak ve 4 Ocak için porsiyonlar ve günlük hedef farkları](images/week-swap.png)

### Seçmeden önce alışveriş farkını inceleme

**Bu günün alternatiflerini incele** bölümünde bir seçenek seç ve **Haftalık alışverişe etkisi** satırını aç. Tablo mevcut haftayla bu seçeneğin kullanıldığı haftayı karşılaştırır. Eklenen, çıkarılan veya miktarı değişen malzemeler görünür. Aynı kaynaktaki ve aynı hazırlama biçimindeki doğrudan besinler ve tarif malzemeleri birlikte toplanır. İlk iki miktar aynı görünüyorsa tam kesirleri karşılaştır.

Çiğ alım ve maliyet farkı da görmek istersen önce açık haftanın **Haftalık alışveriş listesi** bölümünde [satın alma hesabını](#çiğ-alım-ve-paket-hesabı) tamamla. Yalnız hesaplanmış ölçümler kullanılır. Bir ölçümü veya fiyatı düzenlediğinde eski karşılaştırma kapanır. Hesaplamayı bitirip alternatifleri yeniden aç.

Örneğin 80 g hazır ürün için 100 g çiğ ürün gerekiyorsa haftalık 100 g yerine 150 g hazır ürün kullanmak çiğ ihtiyacını 125 g'dan 187,5 g'a çıkarır. Paket 125 g ise bir paket yerine iki paket gerekir. Kurgusal paket fiyatı 12,05 TL olduğunda maliyet 12,05 TL artar. Her iki haftada da aynı sayıda paket gerekiyorsa miktar değişse bile o satırın maliyeti değişmez.

**Maliyet farkı** yalnız değişen malzemeleri kapsar. Bunlardan birinin bile fiyatı eksikse toplam fark bilinmiyor olarak gösterilir. Özellikle yeni eklenen bir ürüne mevcut listedeki başka bir ürünün fiyatı aktarılmaz. Değişmeyen bir malzemenin fiyatı bilinmiyorsa fark hesaplanabilir, fakat haftalık toplam bilinmez. Bütçe ve fiyatlar seçenek sırasını etkilemez.

Ekrandaki kurgusal örnekte her paket 100 g. Salatalık bir paket azalınca maliyet 24 TL düşüyor. Bir paket domates eklenince 12,05 TL artıyor. Bulgur 50 g azalsa da her iki hafta için 14 paket gerekiyor. Toplam fark 11,95 TL azalış. Paket bilgileri ve fiyatlar yalnız bu deneme için girildi.

![Tek günlük seçimin haftalık net miktarlara, paket sayılarına ve maliyete etkisi](images/week-shopping-impact.png)

### Haftalık maliyetleri karşılaştırma

Bir gün seçip **Bu günün alternatiflerini incele → Haftalık maliyetleri karşılaştır** bölümünü aç. **Bütçe gir** ile haftalık alışveriş listesindeki bütçe alanına ulaşabilirsin. Tutarı değiştirince tablo güncellenir. Seçeneklerin sırası korunur. Tablodaki bir seçeneğe tıklayarak ayrıntılarını incele. Haftayı değiştirmek için **Bu seçeneği haftaya al** düğmesini kullan.

**Tutar** sütunu yedi günün tamamını kapsar. Örneğin 12/13 fiyatlıysa ara toplam yalnızca fiyatı bilinen 12 malzemeyi içerir. Bu tutar bütçeyi geçiyorsa en az ne kadar aştığını görebilirsin. Ara toplam bütçeye eşit veya daha düşükse kalan malzemenin fiyatı girilene kadar bütçeye uygunluk belirsizdir.

**Eksik fiyatları incele** bölümünde mevcut hafta ile seçili alternatifin eksiklerini görebilirsin. Önce mevcut haftadaki ürünlerin hesabını tamamla. **Hesaba git** ilgili hazırlama biçiminin formunda ilk boş alana götürür. Hesap değişince gün alternatifleri kapanır. Yeniden açtığında güncel tutarları görürsün.

Kurgusal örnekte 13 malzemenin tamamı fiyatlandırıldı. Mevcut hafta 1.168,45 TL tutuyor. İlk seçenek maliyeti 11,95 TL azaltarak 1.156,50 TL bütçeye tam olarak uyuyor. Tabloda ikinci seçeneği incelemek mevcut haftanın tutarını değiştirmiyor.

![Mevcut haftanın ve üç gün alternatifinin aynı bütçeyle karşılaştırılması](images/week-budget-options.png)

#### Yalnız seçenekteki ürünü fiyatlandırma

1. **Eksik fiyatları incele** bölümünde **Yalnız seçenekte** yazan ürünün FDC numarasını ve hazırlama biçimini kontrol et. **Seçenek için hesapla** düğmesini kullan.
2. Çiğ örnek ağırlığını, hazır net miktarı ve ölçüm dayanağını gir. Paket sayısını görmek için ambalaj hariç paket gramını da belirt. Fiyatı biliyorsan **Paket fiyatı ekle** ile tutarı, tarihi, bölgeyi ve kaynağı gir. Bilinmeyen fiyatı boş bırakmak için kutuyu işaretleme. Sıfır ücret alınmadığı anlamına gelir.
3. **Karşılaştırmayı güncelle** ile sonucu incele. Aynı ürün ve hazırlama biçimini kullanan açık seçeneklerin her biri kendi haftalık miktarıyla hesaplanır. Mevcut haftanın listesi ve aday sırası korunur.
4. **Seçenek hesabını düzenle** ile bilgileri değiştirebilir veya hesabı kaldırabilirsin. **Düzenlemeyi iptal et** son hesaplanan tutara döner. Seçenekleri kapatmak, günü değiştirmek veya mevcut haftanın ölçümünü güncellemek yeni ürün hesaplarını temizler. **Bu seçeneği haftaya al** ile hafta değişir. Bütçe, ölçüm ve fiyatlar yeni listeye ya da arşive aktarılmaz. Geri alma bu girdileri geri getirmez.

#### Tek fiyat eksikken bütçe

Haftalık bütçeden bilinen ara toplam çıkarılır. Yalnız bir malzemenin fiyatı eksikse ve paket sayısı biliniyorsa kalan kuruş, paket sayısına bölünür. Kuruş kesri atılır. Ara toplam bütçeyi aşmışsa sınır gösterilmez. Bu hesap fiyat alanını doldurmaz. Bütçeye uygunluk son fiyat girildiğinde değerlendirilir.

Örneğin 44,11 TL bütçenin 20,00 TL'si diğer malzemelere ayrıldığında iki paket domates için 24,11 TL kalır. Paket başına en çok 12,05 TL ödenebilir. Bu tutarı girince haftalık toplam 44,10 TL olur ve bir kuruş kalır.

![İlk seçenekte iki paket domates için hesaplanan fiyat sınırı ve fiyatı bilinmeyen haftanın ara toplamı](images/week-option-purchase.png)

### Yenilemeyi karşılaştırma ve geri alma

Bir günü veya serbest günleri yeniledikten sonra **Son yenilemeyi karşılaştır** bölümünü aç. Değişen tarihlerden birini seçince öğünlerde hangi besin, tarif veya gramajın değiştiğini görürsün. Tablodaki **Önce** ve **Sonra** sütunları o günün enerji ve makro toplamlarını gösterir. **Alışverişte değişen miktarlar** haftaya eklenen, listeden çıkan veya net miktarı değişen malzemeleri gösterir. Aynı besinin farklı kaynak ve hazırlama biçimleri ayrı kalır. Yuvarlanmış miktarlar aynı görünüyorsa tam kesirleri karşılaştır.

**Son yenilemeyi geri al** önceki yedi günü ve alışveriş listesini birlikte getirir. **Yenilemeyi yinele** ile yeni haftaya dönersin. Bir günün sabitlenmesi geri almaya veya yinelemeye engel olursa düğmenin altında ilgili tarih görünür. Yalnız o günlerin işaretini kaldırman yeterlidir.

Geçmiş yalnız son başarılı değişikliği tutar. Sonuç vermeyen veya iptal edilen yenileme bu adımı silmez. Arama ayarlarını değiştirdiğinde ya da önizlemeyi kapattığında geçmiş temizlenir. Geri alma ve yineleme açık editörü ve kayıtlı planları değiştirmez. Kaydetme ve uygulama sırasında ekranda seçili olan hafta yeniden doğrulanır.

### Haftayı kaydetme ve yeniden açma

1. **Kayıtlar** ekranından v3 danışanını aç. Haftalık önizlemede son seçimlerini yaptıktan sonra **Hafta başlığı** alanını doldur. **Yedi günü kaydet** düğmesine bas. Onayda danışan adını, başlığı ve tarih aralığını kontrol et.
2. Uygulama günleri ve malzeme listesini yeniden hesaplar. Kaynak veya seçim değişmişse önizlemeyi yenile. Başarı durumunda yedi günlük plan birlikte arşive eklenir. Açık taslak ve önceki planlar korunur. Aynı vaka sürümüne aynı başlık, tarihler, satırlar ve hedeflerle tekrar kayıt gönderirsen ikinci kopya oluşmaz.
3. **Plan arşivi → Arşiv görünümü → Haftalık menüler** yolunu izle. **Kayıtlı haftalar** alanından başlangıç tarihi ve başlığı seç. Tarihi genişletince o günün öğünleri, enerji ve makro toplamları görünür. **Haftalık alışveriş listesi** kayıtlı satırlardan yeniden hesaplanır. Yalnız tarifte bulunan malzemenin adı kayıtta yoksa FDC numarası gösterilir.
4. **Günü aç** ile bir günü editöre almak ayrıca onay ister. Açtığın günün yeni sürümünü kaydedebilirsin. İlk haftanın yedi günü ve alışveriş listesi aynı kalır. Son sürümlere **Planların son sürümleri** görünümünden ulaşabilirsin.

Kayıt günlük karşılaştırma hedeflerini içerir. Hangi hedeflerin zorunlu olduğu, öğün sınırları, kilitler, dışlamalar, tercihler ve seçilmeyen seçenekler saklanmaz. Arşivi açmak eski aramayı tekrar çalıştırmaz. [Kayıt ve yedek davranışı](client-workspace.md#haftalık-menü-arşivi)

### Haftalık planı ve alışveriş listesini yazdırma

Arşivde haftayı seçip **Haftalık çıktı önizlemesi** düğmesine bas. **Yedi günlük plan** her tarihi yeni sayfada başlatır. Uzun günler ek sayfalara taşabilir. Öğün saatleri, besin veya tarif adları, net gramlar, günlük enerji ve makro toplamları ilk kayıtlı sürümlerden gelir. **Alışveriş listesi** haftalık malzeme toplamlarını, kaynakları ve hazırlama biçimlerini gösterir. Açık listede [satın alma hesabı](#çiğ-alım-ve-paket-hesabı) yaptıysan ilgili satıra çiğ alım miktarı, varsa paket sayısı, ölçüm ve dayanak eklenir. Çıktı açıldıktan sonra tamamlanan hesaplar için önizlemeyi yeniden aç.

**Yazdır / PDF kaydet** seçili bölüm için sistemin yazdırma penceresini açar. A4 ve 15 mm kenar boşlukları önerilir. Yazıcı ayarlarına göre sayfa sonları değişebilir. Çıktıda kayıtlı hafta başlığı yer alır. Danışan adı ve kimliği otomatik eklenmez. Başlığa kişisel bilgi yazma. PDF dosyalarını proje dışında tut. **Arşive dön** veya Escape ile önizlemeyi kapat.

## Gün toplamı ve hedefler

Hedef içeren bir plan açıldığında porsiyon düzenlemeleriyle karşılaştırma yenilenir. Her satırın ölçeği sıfırdan başlar ve hedef üst sınırı ile gün toplamının büyük olanında biter. Nokta gün toplamını, çizgi tek hedefi, bant hedef aralığını gösterir. Fark aralık içinde sıfırdır, dışında en yakın sınıra göre hesaplanır. Yüzde yalnız pozitif tek hedefte gösterilir. Eksik veride veya ölçek bütünüyle sıfırsa grafik çizilmez. Hedefler kayıt gününe aittir. Şablonlar hedefleri devralmaz.

## Arşivden menü şablonu kullanma

V3 danışanının menü editöründe tekrar kullanacağın menüye ayırt edici bir başlık ver. Boş öğünleri de saklamak için **Taslağı sakla** seçeneğini kullan. Aynı danışanın arşivinde başlığı ara, planı, öğünü veya taslağı seç ve **Şablon olarak kullan** düğmesine bas.

Onay verdiğinde açık menü, düzenleme geçmişi ve bağlı formlar sıfırlanır. Otomatik taslak kapanır. Yeni plan bugünün tarihiyle açılır. Öğün sırası, saatler, gramajlar ve kayıtlı besin değerleri korunur. Katalog yenilenmez. Kaynak kaydın başlığı, notu ve hedefleri taşınmaz. Başlığı ve tarihi kontrol edip **Ayrı plan kaydet** ile yeni bir seri oluşturabilirsin. Kaynak arşiv kaydı korunur.

Her öğünün altındaki **Öğünü kopyala** düğmesi aynı saat, besinler ve gramajlarla hemen altına bağımsız bir öğün ekler. Boş öğünler de kopyalanabilir. Yeni besinler seçili hale gelen kopyaya eklenir. Kopya gün toplamına dahil edilir. Kopyalamayı Ctrl+Z ile tek adımda geri alabilirsin.

## Menüde geri alma ve yineleme

Menü editöründe **Geri al** (Ctrl+Z) ve **Yinele** (Ctrl+Y veya Ctrl+Shift+Z) son 50 düzenleme için kullanılabilir. Öğün adı, saat ve gram alanlarında odak değişmeden yapılan yazım tek adım sayılır. Öğün ve besin ekleme, taşıma, silme, planı temizleme ve optimizasyon sonucunu uygulama da geçmişe girer. Yeni bir düzenleme yineleme listesini temizler. Arama, arşiv bilgileri ve klinik form alanları menü geçmişine girmez.

Geçmiş yalnız açık oturumun belleğinde tutulur. Editöre bir arşiv kaydı yüklendiğinde veya vaka değiştiğinde sıfırlanır. Geri alma kayıtlı sürümleri silmez. Düzenlenen menü yeniden hesaplanır ve kaydedilmemiş olarak işaretlenir. Otomatik taslak kaydı açıksa geri alınan hali de taslağa yansır.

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

## Yarım kalan vaka düzenlemesini kurtarma

Kayıtlı bir v3 danışanını açıp **Vaka taslağını bu oturumda otomatik koru** seçeneğini işaretle. Son değişiklikten bir saniye sonra etiket, yaş, cinsiyet, boy ve ağırlık yerel olarak korunur. Eksik sayılar ve boş alanlar da taslakta kalabilir. Son başarılı kayıt zamanını kontrol et. Yazma tamamlanmadan kapanırsa son değişiklikler kaybolabilir.

Uygulamayı açtığında **Kayıtlar** bölümünde **Vaka taslağı var** işaretli danışanı seç. **Vaka taslağını geri getir** ile alanları forma aktar. Kayıtlı vaka ancak **Vakayı güncelle** ile değişir. Başka bir vaka sürümüne taslak aktarılamaz.

Otomatik korumayı kapatmak yeni yazmaları durdurur. Mevcut kopyayı silmek için **Korumalı taslağı sil** seçeneğini kullan. Açık form değişmez. Vaka değiştirirken veya uygulamadan çıkarken korumalı kopya saklanır. Yeni vaka sürümü kaydedildiğinde önceki sürümün taslağı kaldırılır. Ayrı kopya kaydetmek asıl danışanın taslağını silmez.

Bu kopya aynı Windows profiline bağlıdır ve veritabanı yedeklerine dahil edilmez. İlk kaydı yapılmamış vakalar bu kapsamın dışındadır. Menü taslakları için [plan arşivini](client-workspace.md) kullan.

## Görüşme ve laboratuvar taslakları

Kayıtlı v3 danışanında **Danışan takibi** ve **Laboratuvar** ekranlarında otomatik korumayı ayrı ayrı açabilirsin. Her formun aynı vaka sürümünde bir yerel kopyası vardır. Son düzenlemeden bir saniye sonra yazma başlar. Kapanmadan önce son başarılı koruma zamanına bak. Yeniden açtığında **Kayıtlar** listesindeki taslak işaretlerini kontrol et. İlgili formda **Görüşme taslağını geri getir** veya **Laboratuvar taslağını geri getir** düğmesini kullan.

Görüşmede yeni kayıt veya düzeltme seçimi, tarih ve elle girilen ölçümler saklanır. Laboratuvarda ölçüm, sınırlar ve elle girilen karşılaştırma alanları saklanır. Geçmiş ölçüm seçimini ve kaydetme tercihini yeniden yap. Referans ve karşılaştırma onaylarını tekrar kontrol et. Oturumdaki sonuç tablosu taslağa girmez.

Formu sıfırlamak veya görüşmeden vazgeçmek korumalı kopyayı silmez. **Korumalı taslağı sil** yalnız o formun kopyasını kaldırır. Laboratuvar ölçümünü danışana kaydettiğinde aynı içeriğe sahip korumalı laboratuvar taslağı temizlenir. **Vakayı güncelle** ve **Görüşmeyi kaydet** yeni sürüm oluşturur. Önceki sürümün üç yerel taslağı da kaldırılacağından önce diğer formları gözden geçir.

## Danışan takibi

V2 veya v3 kaydı açınca [Danışan takibi](followup.md) bölümünde tarihli antropometri ve kompozisyon grafikleri görünür. Son görüşmeyi düzeltebilir veya daha yeni bir tarih için ölçüm girebilirsin. Açık görüşme formu kaydedilene veya iptal edilene kadar temel vaka alanları kilitlenir.

## Pencereyi kapatma

Kaydedilmemiş vaka, görüşme, plan veya laboratuvar girdisi varken Windows penceresini kapatmak onay ister. İptal, açık formu ve düzenlemeleri korur. Kaydetmeden çıkmayı onayladığında yalnız diske yazılmış kayıtlar korunur. Kaydetmek istiyorsan çıkışı iptal edip ilgili bölümün kayıt işlemini kullan. Otomatik plan taslağı açıksa da resmî plan sürümü oluşturulmamış değişiklikler için uyarı görebilirsin.

Kayıt sürerken pencere açık kalır. Sonucu kontrol edip yeniden kapat. Kapanış koruması yüklenemezse veri giriş ekranı açılmaz. Bu koruma normal pencere kapatma işlemini kapsar. İşlemi zorla sonlandırma, çökme veya elektrik kesintisinde onay gösterilemez.

## Testler

Testler için proje kökünde AGENTS.md komutunu, desktop içinde npm test (Edge) ve src-tauri içinde cargo test --locked çalıştır. Tarayıcı testi Tauri yanıtlarını taklit eder. Rust testi kurgusal veriyi gerçek Python servisine gönderir ve veri tabanını açmaz.
