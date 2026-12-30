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

### Aday çıkmadığında

- Günlük zorunlu üst sınır, öğünlerin zorunlu alt sınırları toplamından küçükse arama başlamaz. Tüm öğünlerin üst sınırları biliniyorsa günlük alt sınır için de benzer kontrol yapılır. Kilitli öğünlerin gerçek değerleri kullanılır.
- Kahvaltıdaki hazır seçeneklerle enerji üst sınırına deneme için 20 kcal yazarsan mevcut seçenekler 384,58–545,72 kcal arasında kalır. Panel karşılanamayan sınırı gösterir. Başka bir seçeneğin miktarını veya sınırını kendiliğinden değiştirmez.
- En düşük ve en yüksek değerler, dışlamalardan sonra her öge için ayrı hesaplanır. Ara değerler veya farklı ögelerin uçları aynı menüde bulunmayabilir. Tek başına aralığın dışında kalan sınır yoksa ihlal ve eksik veri sayılarını incele. Bir birleşim birkaç sınırı aynı anda aşabilir.

### Dört zorunlu aralıkla deneme

Boş bir örnek günde Kahvaltı, Öğle ve Akşam için başlangıç seçeneklerini koru. **Örnek hedefleri doldur** düğmesine bas. Enerjiyi 1700–1800 kcal olarak değiştir. Protein 80–90 g, toplam karbonhidrat 220–225 g, yağ 55–60 g kalsın. Dört satırda da **Zorunlu** kutusunu işaretle. Tercih ve dışlama listelerini boş bırak. Bu sayılar yazılımı denemek için seçildi.

USDA SR Legacy 2018-04 ile 1536 birleşimden dördü tüm aralıkları sağladı. Gram farkları birleştirilince iki ayrı içerik kaldı. Aynı seçeneklerle aşağıdaki toplamları karşılaştırabilirsin.

| Alternatif | Enerji (kcal) | Protein (g) | Toplam KH (g) | Yağ (g) |
|---|---:|---:|---:|---:|
| 1 | 1731,32 | 86,543 | 223,9786 | 57,392 |
| 2 | 1734,32 | 86,773 | 224,2386 | 57,482 |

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

**Bu günün dışında bırak** seçilen FDC numarasını doğrudan veya tarif içinde taşıyan öğün seçeneklerini eler. Sabit bir satırda çakışma varsa arama durur. Rapor, elenen öğün seçeneklerinin sayısını ve ilgili satırları gösterir. **Eşitlikte tercih et** yalnız bütün hedeflere uzaklıklar eşitse devreye girer. Bir besin gün içinde kaç kez geçerse geçsin bir kez sayılır.

Bu listeler yalnız açık arama içindir. Kayıtla birlikte saklanmaz. Bir FDC numarası aynı türdeki tüm besinleri temsil etmez. Özellikle alerji, intolerans ve çapraz temas için ayrı inceleme gerekir.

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
