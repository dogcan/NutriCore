# NutriCore mimarisi ve devralma raporu

15 Aralık 2026 · v0.9.0 · Akıllı menü optimizasyonu · Windows · Python 3.13.16 · Pydantic 2.14.4 · pytest 9.2.0

Yerel main, origin/main izleme kaydı ve v0.3.1 etiketi inceleme başında aynı commit üzerindeydi. Çalışma ağacı temizdi. Uzak sunucu yeniden sorgulanmadı. README sürüm rozeti inceleme sonrasında güncellendi.

## v0.9.0 sonrası çalışma durumu

Windows kapanışında desktop/src/closeGuard.ts ana pencerenin Tauri onCloseRequested olayını dinler. Önce varsayılan kapanışı durdurur. api.ts üzerinden başlatılan kayıt ve geri yükleme istekleri sürerken çıkışı engeller. Kaydedilmemiş veri varsa kullanıcı onayından sonra destroy çağrılır. Tarayıcıda sayfadan ayrılma için beforeunload korunur. desktop/src-tauri/capabilities/close.json yalnız yerel ana pencereye olay dinleme, dinlemeyi kaldırma ve pencereyi sonlandırma izinleri verir.

Session açık vakaları UUID ile tutar. Etiket konsolda seçim içindir. Menü 37 → 7 ilk kayıtta aynı UUID ile INSERT yapar. 37 → 1 ayrı kopya üretir. Eski v1 dosyasında yalnız kopya oluşturulur. [İsteğe bağlı v2 geçişi](docs/client-migration.md) ile konsol ve masaüstü aynı clients.revise işlemini kullanır. BEGIN IMMEDIATE yazma kilidini aldıktan sonra son sürüm UUID’sini denetler. Eşleşirse yeni sürüm ekler. Çakışma durumunda işlem geri alınır. V3 dosyası [plan ve ölçüm geçmişini](docs/client-workspace.md) ekler.

app/database/client_schema.py üç şemanın tam SQL tanımını ve korumalı içerik doğrulamasını içerir. app/database/protection.py Windows kullanıcı kapsamındaki DPAPI çağrısını paylaşır. app/database/client_migrations.py tam dosya işlemlerini, app/services/client_maintenance.py çevrimdışı komutları yürütür. V2’de danışan ve sürüm kimlikleri, ilişkiler ve sıra numaraları SQLite içinde görünür. Vaka verileri ve bu verilerin hangi sürüme ait olduğu DPAPI içeriğinde tutulur.

Konsolda her kimlik için ayrı öğün ve günlük plan listeleri bulunur. None anahtarı bağımsız taslağa ayrılır. Stres ve rapor tercihleri çalışma oturumunda UUID ile aranır. Masaüstünde geçiş onaylanınca React editör ve laboratuvar bileşenlerini yeni anahtarla oluşturur. Önceki bileşenlerin sonuçları yeni oturuma aktarılmaz. V3 üzerinde günlük plan taslakları elle veya oturuma özel otomatik kayıt seçimiyle saklanabilir.

app/services/workspace.py iki arayüzde sahipliği ve sürüm çakışmasını denetler. app/database/workspace.py içerikleri DPAPI ile korur. workspace_records içinde danışan ve vaka sürümü bileşik yabancı anahtardır. Seri, sıra ve kayıt kimliği açıktır. Şifreli içerikteki bilgiler satırla karşılaştırılır. Sürüm ekleme ve ilişkili taslağı temizleme aynı işlemde yapılır. Bütün danışan yedeği geri yüklenirken sürüm, plan ve ölçüm bağlantıları yeni kimliklere taşınır.

Masaüstü kayıtlı satırları kayıt kimliği ve öğün/satır konumuyla ister. Python satırı ilgili danışanın kaydından çözer. Yeni satırlar ve açıkça istenen güncel hesap için besin kataloğu salt okunur açılır. Klinik modüller ve optimizasyon aynı çözümlemeyi kullanır. Eski sürüm bölümleri yayın tarihindeki davranışı anlatır.

## İşleyiş

`main.py` → `app/services/case_view.py:run` → konsol menüleri. Vaka ve besin kataloğu iki ayrı akış izler. Vaka raporu henüz öğün tüketiminden günlük alım üretmez.

| Alan | Kaynak | v0.3.1 kapsamı |
|---|---|---|
| Vaka | app/models/patient.py, case.py | Pydantic ile hasta, klinik ve beslenme anamnezi. Case 20–120 yaşla sınırlı. Session çoklu vakaları bellekte tutar. |
| Antropometri | app/engine/anthropometry.py, circumferences.py, weight_reference.py, adjusted_weight.py ve app/clinical/waist.py, whtr.py | BKİ sınıflaması, çevreler, bel/boy, referans aralığı ve düzeltilmiş ağırlık senaryoları |
| Geçmiş ve kompozisyon | app/engine/weight_history.py, composition.py | Tarihli ağırlık değişimi, GLIM istemsiz kayıp bileşeni, yağ ve yağsız kütle, EWGSOP2 kavrama ve ASMI karşılaştırmaları |
| Kaynaklar | app/references.py, app/clinical/rules.py | Kod içi kayıtlar ve kaynak kimliği kontrolü. Yardımcı bağlantılar LINKS içinde. |
| Enerji | app/engine/energy.py, app/clinical/energy_choice.py, activity.py, goals.py, stress.py | Denklem karşılaştırması, yöntem seçimi, aktivite ve PAL, hedef senaryoları ve stres kontrolleri |
| Gereksinimler | app/engine/macros.py, protein.py, fluid.py, minerals.py | Ders, TÜBER ve AMDR profilleri, protein aralığı kesişimi, su ve ter kaybı, mineral referansları |
| Rapor | app/clinical/assessment.py, app/services/assessment.py, report_details.py | Oturum tercihleriyle güncel vakadan hesaplar ve ekrana yazar. Genel hesaplar için uygunluk sınırlamaları var. |
| Arama ve analiz | app/database/turkish.py, filters.py, portions.py ve app/services/extended_view.py | Türkçe öneriler, filtre, karşılaştırma, yoğunluk, ev ölçüleri, fire, BCAA, lösin/protein ve EPA+DHA özeti |
| Reçete | app/database/recipes.py, batch_cards.py, card_matches.py ve app/engine/batch.py | Tarif, ev ve TBS kartı, ölçekleme, adet dönüşümü, kullanıcı seçimiyle USDA eşleştirme profilleri |
| Pişirme | app/engine/cooking.py, integrated.py, balance.py | Seçili katsayılar, tek porsiyon analizi, eksik satırlar, koşullu su ve yağ dengesi |

`app/utils` boş paket. `docs/sql_01.sql` ile `sql_10.sql` arasında SQL çalışmaları bulunur. `requirements.txt` bağımlılıkları sabitler. [Güvenli test komutu](AGENTS.md) ile ilk incelemede 35 test dosyasında 810 test geçti. Bu sonuç yalnız incelenen sürüme aittir.

## Katalog ve kayıtlar

`catalog.py` varsayılan olarak LOCALAPPDATA altında NutriCore klasörünü kullanır. foods.sqlite3 ve sentetik practice.sqlite3 farklı application_id değerleri taşır. Boş dosyada şema oluşturulabildiğinden uygulamayı açmak salt okunur bir kontrol sayılmaz.

- `schema.sql` kaynak, besin, takma ad, öge, değer ve porsiyon tablolarını kurar. composition görünümü her besin ile öge çiftini oluşturur. Eksik miktar NULL kalır.
- `usda.py` depodaki `data/sr2018.zip` için SHA-256 ve birim kontrolü yapar. Geçici test kataloğunda 7.793 besin, 14 tanım ve 99.136 değer var. 13 öge aktarılır. Kullanılabilir karbonhidrat alanı boş kalır.
- `extended.py` ve `extended.csv` ile 67 tanım eklenince 81 tanım ve 428.539 değer oluşur. `tr_sr.csv` 171 Türkçe öneri içerir. Başlangıçta doğrulanmış sayılmazlar. Porsiyon aktarım testi 14.431 kayıt bekler. Bu sayılar yerel kullanıcının kurulumunu ölçmez.
- Menü 28 aynı tarifin revizyonunu kontrol ederek satırları değiştirir. Önceki içeriği arşivlemez. Menü 30 kartları parent üzerinden önceki kayda bağlar. Menü 31 profili kart kimliğine bağlar. Menü 32 senaryoları kalıcı değildir.

## İnceleme sonrası düzeltmeler ve kalan işler

- Patient artık değiştirilemez. Güncellemeler Case.correct ile doğrulanır. Sonlu olmayan boy ve kilo reddedilir.
- assessment.compute için Preferences.context içinde onaylanmış genel bağlam gerekir. Menü bu bilgiyi iki onaydan sonra oluşturur. Doğrudan çağıranlar aktif stres kaydını ayrıca iletmelidir. Beslenme anamnezi değiştiğinde menü eski tercihleri siler.
- BKİ sınıflaması, hedef, enerji seçimi ve protein ekranı bmi_decimal kullanır. GLIM ağırlık kaybı karşılaştırması iki akışta aynı loss_threshold işlevinden gelir.
- engine/nutrient_totals.py içinde amount bilinen katkıyı, complete_amount yalnız eksiksiz toplamı verir. gaps birden başlayan satır konumlarıdır. Katalog dışarıya eksik besin kimliklerini döndürür. Klasik tarif eksik toplamı kapatır. Bütünleşik analiz eksik katkıyı ≥ ile gösterir.
- database/composition.py reçete satırlarını 500'lük gruplarda okur. Tekrarlanan malzemeler ve giriş sırası korunur. Veritabanı şeması değişmedi.
- Uygulama URL’leri app/references.py içinde toplandı. SOURCES bibliyografik kayıtları, LINKS yardımcı bağlantıları tutar. reference_url iki grubu da çözer. app/services/sources.py eski içe aktarımları destekler.
- Klinik hesap, protein karşılaştırması, sporcu özeti, verim ve porsiyon hesapları konsol dışında çağrılabilir. Klinik, motor ve veritabanı paketlerinin arayüz bağımlılıkları otomatik test edilir. Bazı reçete fonksiyonları SQLite bağlantısı alır.
- Enerji katsayıları ondalık veya tam sayı sabitleridir. Besin miktarı contribution içinde metin üzerinden Decimal değerine çevrilir. Kaynak ve porsiyon sütunları SQLite REAL olarak kalır. Önceden depolanmış ikili sayıların kaybettiği hassasiyet geri kazanılamaz.
- .gitignore yaygın yerel veritabanı ve yedek uzantılarını dışlar. Dışa aktarılan raporları ve klinik verileri proje dışında tut.

## Danışan listesi

V2 ve v3 için `clients.entries` danışan ve sürüm satırlarını tek bir LEFT JOIN ile okur. Sıralama danışan ekleme sırasının tersi ve her danışan içinde artan sürüm numarasıdır. Sürümü olmayan danışan da listede açılamayan kayıtlara sayılır. Python, SQLite imlecini ana iş parçacığında tutar ve en fazla 128 satır alır. İlk grup 32 satırdan küçükse doğrulama sıralı yapılır. Büyük listelerde en fazla dört iş parçacığı sekizer satırlık grupları açıp doğrular. Sonuçlar sorgu sırasıyla tüketilir. Sürüm zincirinde boşluk veya doğrulanamayan tek bir eski kayıt bile varsa o danışanın son sürümü gösterilmez.

Windows işlev bağlantıları süreç içinde yeniden kullanılır. DPAPI tamponları her çağrıya özeldir. Açılmış vaka içerikleri istekler arasında önbelleğe alınmaz. [Listeleme ölçümleri](docs/client-workspace.md) Python ve arayüz maliyetlerini ayrı gösterir.

## Masaüstü menü taslağında boş öğünler

SQLite tabloları ve v3 sürümü değişmez. Yalnız boş öğün içeren taslakların korumalı Plan içeriğine isteğe bağlı `empty_meals` alanı eklenir. Her öğünün sıfırdan başlayan konumu, adı ve saati saklanır. `entries` yalnız dolu öğünleri içerir. Besin satırı referansları bu diziyi indeksler. Yeni alan boşsa serileştirilmez. Eski kayıtların yeniden yazılması gerekmez.

Önceki paketlerin katı doğrulaması yeni alanı içeren çalışma arşivini reddedebilir. Geçişten önce tam yedek al ve kullanılan tüm istemcileri güncelle. Geri dönüş için eski yedeği ayrı bir dosyada doğrula. Sonraki değişiklikleri korumak için önce yeni uygulamayla ayrı güncel yedek al. Eski yedeğin üzerine yazma.

## Yerel vaka, görüşme ve laboratuvar taslakları

Masaüstünde kayıtlı v3 vakasının isteğe bağlı kurtarma kopyaları `case_drafts` dizininde tutulur. Vaka dosyasının adı danışan ve sürüm UUID çiftinden oluşur. Görüşme ve laboratuvar dosyaları sırasıyla `-visit` ve `-lab` eklerini kullanır. DPAPI ile korunan başlık UUID çiftini ve form türünü taşır. Her taslak yalnız izin verilen form alanlarını, zamanını ve her yazmada yenilenen kimliğini içerir. Klinik onaylar ve hesaplanan sonuçlar aktarılmaz. Tamamlanmamış alanlar hesaplama veya kayda geçmeden önce olağan doğrulamadan geçer.

Okuma güncel sürümü kontrol eder. Yazma ve silme sırasında BEGIN IMMEDIATE ile diğer vaka yazmaları sıralanır. Beklenen taslak kimliği farklıysa işlem reddedilir. Geçici dosya aynı dizinde diske yazıldıktan sonra os.replace ile yayımlanır. Danışan silindiğinde veya sürüm değiştiğinde önceki dosya işlem tamamlandıktan sonra kaldırılır. Temizleme engellenirse eski kopya diskte kalabilir. Sürüm denetimi eski taslağın yeni sürümle açılmasını engeller. Dosyalar SQLite yedeklerine girmez.

## Şema geçişi

### Hazırlanmış dosyayı etkinleştirme ve geri dönüş

1. Çevrimdışı bakımda etkin `clients.sqlite3`, aday ve yeni tam yedek hedefi ayrı yollardır. Kaynak ve adayın kimliği, şeması, tüm içerikleri ve yardımcı dosyaları denetlenir. Önizleme yazmaz.
2. V1 veya v2 → v3 için çalışma geçmişi boş olmalı. Danışan kimlikleri, vaka içerikleri ve varsa sürüm kimlikleri eşleşmeli. V3 → eski sürüm için aynı koşullar geçerlidir. Sonraki kayıtlar yalnız açık arşivleme seçimiyle tam v3 yedeğinde bırakılabilir. Eski danışanların geçmişi v3 geçmişinin başıyla eşleşmelidir.
3. Uygulama öncesinde etkin dosyayı yeni hedefe SQLite backup ile kopyala. Doğrulanmış yedeği ve adayı salt okunur işlemlerde açık tut. Etkin dosyada yazma kilidini alıp yedekle tekrar karşılaştır. Şemayı ve korumalı satırları aynı SQLite işlemi içinde aktar. Tablo sırası yabancı anahtarları korur. İçerikleri doğrula, user_version değerini en son değiştir ve şemayı yeniden kontrol et. Hata olursa işlemi geri al.
4. Başarılı işlemden sonra bakım komutu dosyayı yeniden açıp doğrular. Yeni yedek ve aday korunur. Başarısız son denetim ayrı bildirilir. Yerel form taslakları veritabanının dışında kalır. Kurulu paketteki deneme ayrıca yapılır.
5. Kesintide kalan rollback journal için yalnız açık kurtarma komutu, geçerli işlem öncesi yedekle ve WAL/SHM yoksa çalışır. Etkin dosya ve günlük birlikte korunur. SQLite gerektiğinde kendi kurtarma işlemini yürütür. Kilit altında içerik yedekle eşleşiyorsa user_version aynı değerle yeniden yazılarak SQLite işlemi tamamlanır. Yardımcı dosyalar elle silinmez.

### Yeni danışan dosyalarında v3 planı

Konsol ve masaüstü ilk kayıtta aynı save_versioned işlemini kullanır. Etkin dosya yoksa v3 oluşturulur. Windows üzerinde os.rename hedef zaten varsa işlemi reddeder. Windows dışındaki yayınlama yolu os.link kullanır. Profil koruması olmadan kayıt oluşturulamaz.

1. Yalnız etkin dosya bulunmadığında yeni dosya hazırla. Boş, okunamayan veya şeması uyumsuz mevcut dosyayı yeni kurulum sayma. Mevcut v1, v2 ve v3 dosyalarının yazma davranışını koru. Yardımcı SQLite dosyaları veya bozuk bağlantı varsa dur.
2. İlk vaka için danışan ve sürüm kimliklerini hazırla. Model doğrulaması ve Windows profil koruması başarılı olmadan dosya oluşturma. Etkin dosyayla aynı dizinde yalnız bu işleme ait benzersiz bir geçici dosya aç.
3. Tek yazma işleminde mevcut v3 şemasını kur, danışanı ve ilk vaka sürümünü ekle. Bütünlük, yabancı anahtarlar, ilk vakanın eşitliği ve boş çalışma geçmişini denetle. Sürümü en son 3 yap. Dosyayı kapatıp salt okunur doğrulamayı tekrarla.
4. Doğrulanmış dosyayı mevcut hedefin üzerine yazmayan atomik bir işlemle etkinleştir. Eşzamanlı ilk kayıt hedefi oluşturmuşsa işlemi iptal et ve listeyi yenilet. Hata durumunda yalnız bu işlemde oluşturulduğu bilinen geçici dosyayı temizle. Etkinleştirme sonrasındaki yedek uyarısı kayıt hatası sayılmaz.
5. İlk kaydı yeniden açıp aynı kimlik ve sürümle plan ve ölçüm kaydet. Geçici profillerde eksik izin, profil koruması hatası, kesinti, eşzamanlı oluşturma ve eski dosyaların değişmeden açılması için sınamalar ekle. V1 ve v2 testlerinde başlangıç şemasını açıkça kur. Kurulu paket ve hesap aktarımını ayrıca doğrula.

Mevcut dosyaların yükseltilmesi ayrı bir çevrimdışı işlemdir. Aşağıdaki geçiş ve geri dönüş adımları uygulanır. Yeni kayıtlar eklenmiş bir v3 dosyasını eski sürümle değiştirmek veri kaybettirebilir.

### Danışan dosyası için v2 → v3 geçiş planı

Masaüstünde **Yedekler → Kayıt bütünlüğü** üzerinden ayrı v3 kopyası hazırlanır. Önce etkin dosyanın sürümü ve sayıları denetlenir. Onaydan sonra kaynak yeniden doğrulanır. İki yeni hedef de veri klasörünün dışında olmalıdır. V1 için aşağıdaki iki geçiş sırayla çalışır. Ara v2 dosyası ve ara yedeği çıktı dizininde geçici bir klasörde tutulur. V2 doğrudan v3 adımına girer. Kaynak ve özgün sürüm yedeği yeniden karşılaştırılır. Yalnız doğrulanmış v3 çıktısı hedef adıyla yayımlanır. Kaynak ve açık oturum değişmez. İşlem yarıda kalırsa özgün yedek kalabilir. Yeniden denemede boş hedefler seçilir.

1. Yazıcıları kapat. Depo dışında ayrı boş hedef ve korumalı yedek konumları seç. İki kopya ve günlük için yeterli alanı kontrol et. V1 kaynağını önce aşağıdaki v2 geçişinden geçir.
2. V2 kaynağını salt okunur aç. Kimlik, tam şema, bütünlük, yabancı anahtar ve tüm DPAPI içeriklerini denetle. SQLite backup ile ayrı v2 yedeği al ve kaynakla karşılaştır. Var olan hedefleri kullanma.
3. Doğrulanmış yedeği ayrı çıktıya kopyala. Tek işlemde vaka sürümlerine danışan ve sürüm UUID çiftiyle bağlı workspace_records tablosunu ekle. Plan, öğün, taslak ve ölçüm içerikleri kullanıcı kapsamındaki DPAPI ile korunur. Seri içinde sürüm numarası tektir. Eski kayıtlar ve sürüm kimlikleri değişmez.
4. Vaka içeriklerini ve yeni tablonun boşluğunu kontrol et. user_version değerini en son 3 yap. Çıktıyı kapatıp yeniden doğrula. Hatalı çıktıyı kullanma. Otomatik etkinleştirme yoktur. Geri dönüşte önce yeni verileri tam v3 yedeğinde doğrula, v2 yedeğini ayrı boş hedefe çıkar. V2 yeni çalışma kayıtlarını içermez.

### Danışan dosyası için v1 → v2 geçiş planı

Kapsam yalnız clients.sqlite3 dosyasıdır. Uygulama kimliği 0x4E434C49 kalır. Bu geçiş yalnız mevcut v1 dosyalarına uygulanır. Geçiş uygulama açılışında çalışmaz.

1. Konsolu, masaüstünü ve yazan diğer süreçleri kapat. Aynı Windows profilinde, depo dışında erişimi sınırlandırılmış yedek ve çalışma dizinleri hazırla. İki kopya ve işlem günlüğü için boş alanı kontrol et. Mevcut dosyaların üzerine yazma.
2. Kaynağı salt okunur aç. Kimlik, sürüm, tam şema, SQLite bütünlüğü, UUID ve her DPAPI içeriğinin Case doğrulamasını denetle. Hata varsa dur. SQLite backup ile ayrı v1 yedeği oluştur, yeniden aç ve kaynakla karşılaştır.
3. Yedekten boş hedefe tek işlemde aktar. Her records.id bir clients.id olur. Aynı etiketli kayıtları birleştirme. case_revisions tablosunda her danışana ilk sürüm için yeni UUID ve sıra 1 ver. Danışan UUID, sürüm UUID ve sıra numarasını Case ile birlikte kullanıcı kapsamındaki DPAPI ile koru. Gelecekte planlar bu danışan ve vaka sürümü çiftine bağlanacak. Plan ve ölçüm tablolarını bu aşamada oluşturma.
4. Kimlikleri, vaka içeriklerini, sayıları, yabancı anahtarları ve bütünlüğü doğrula. user_version değerini en son 2 yap. Hedefi kapatıp salt okunur yeniden denetle. Hata halinde geçişi durdur, kısmi dosyaları kullanma. Yeni yollarla tekrar dene.
5. Dosya değişimi otomatik değildir. Doğrulanmış hedefi etkinleştirmeden önce özgün dosyayı ve yedeği koru. Geri dönüşte v1 yedeğini ayrı, boş bir hedefe geri yükleyip doğrula. Sonradan eklenmiş v2 kayıtları varsa önce tam v2 yedeğini doğrula. V1 geri yüklemesi yeni değişiklikleri taşımaz.

### Besin kataloğu

Yeni ve mevcut kataloglarda varsayılan user_version 1 korunur. V1 tarif ve kart tablolarını gerekince oluşturur. V2 aynı tabloları baştan eksiksiz bulundurur. Sürüm 2 isteğe bağlıdır. Otomatik geçiş yapılmaz. Eski uygulama v2 dosyasını açamaz.

1. Uygulamayı ve yazan süreçleri kapat. Yeterli alanı ve erişim izinlerini denetle. Depo dışında ayrı, boş bir hedef dizini ve korumalı bir yedek konumu seç.
2. Python API’si `app.database.migrations.migrate_v1_to_v2(source, backup, output)` üç farklı dosya yolu alır. Kaynak salt okunur açılır. İşlev kimliği, sürümü ve bütünlüğü denetler, SQLite backup ile önce v1 yedeğini ardından bu yedekten çalışma kopyasını üretir. Var olan hedeflerin üzerine yazmaz.
3. Tek işlem içinde eksik tablolar eklenir. Beklenen sütunlar, yabancı anahtarlar, görünüm, kayıt sayıları ve bütünlük denetlenir. Sürüm en son değiştirilir. Kopya yeniden açılarak kontrol edilir.
4. Hata halinde üretilen dosyaları kullanma. İşlem içindeki değişiklikler geri alınır. Ayrı dosyalar inceleme için kalabilir. Özgün v1 dosyası yerinde kalır. Yeniden denemede yeni yollar seç.
5. Başarıda bile otomatik dosya değişimi yapılmaz. Ayrı dizinde foods.sqlite3 adlı çıktıyı kontrol et. Geçiş onaylanana kadar özgün dosyayı koru. Geri dönüşte v1 yedeğini ayrı klasörde doğrula. V2 üzerinde sonradan oluşturulmuş kayıtları korumadan sürüm düşürme.

Bu sürümde yalnız geçici, sentetik kataloglar kullanıldı.

## v0.3.2 öğün akışı

Menü 33 → app/services/meal_view.py → app/database/meal.py → app/engine/meal.py. Katalog salt okunur açılır. Türkçe arama için takma ad eklenmez. Menü 32 ile aynı senaryo seçimi kullanılır. Item taban gramı, porsiyon sayısını ve öge sonuçlarını saklar. Line tüketim miktarını belirtir. analyze satırları öge kodu ve birim uyumunu denetleyerek toplar. Bir satır eksikse complete_amount boş kalır. Ayrıntılar [öğün kılavuzunda](docs/meal.md).

## v0.3.3 günlük plan

Menü 34, app/services/daily_view.py üzerinden app/engine/daily.py içindeki günlük hesapları çağırır. Her öğün ayrı hesaplanır. Ortak combine işlevi öğünlerde satırları, günlük planda öğünleri birleştirir. Menü 33 taslağı kopyalanır. Güncel konsolda günlük plan her açık vaka için ayrı tutulur. [Kullanım kılavuzu](docs/daily.md)

## v0.3.4 hedef karşılaştırması

Menü 35 günlük planı yeniden hesaplar. app/clinical/targets.py aktif vaka tercihlerini doğrular. app/engine/targets.py aynı birimdeki değerleri karşılaştırır. Manuel hedefler yalnız o raporda kullanılır. [Kullanım kılavuzu](docs/targets.md)

## v0.3.5 besin değişimi

Menü 36, app/engine/exchange.py ile yeni satırı hesaplar. app/services/exchange_view.py günlük planın kopyasını karşılaştırır ve onayla oturuma uygular. [Kılavuz](docs/exchanges.md)

## v0.3.6 danışan şeması ve geçiş planı

Yalnız kurgusal eğitim vakaları. İlk açık kayıtta kullanıcı profilinde NutriCore/clients.sqlite3 oluşturulur. foods.sqlite3 ve mevcut katalog geçişleri değişmez. Ayrı uygulama kimliği, user_version 1 ve records(id TEXT PRIMARY KEY, payload BLOB) kullanılır. Kimlik rastgele üretilir. Etiket ve Case içeriği Windows DPAPI ile kullanıcı kapsamında birlikte korunur. Her yüklemede Pydantic doğrulaması yapılır. Uygulama içinde hesap ve rol yönetimi yoktur.

Menü 37 ile vaka başına ayrı şifreli yedek alınır. Geri dönüşte önce yedeği doğrula ve oturuma aç. Kontrolden sonra yeni kayıt olarak kaydet. Mevcut kayıtların üstüne yazma. V2 geçişi için [danışan dosyası planını](#şema-geçişi) uygula. Sorun halinde eski dosyaya ve eski uygulamaya dön. Bilinmeyen sürüm ve kimlikte otomatik geçiş yoktur.

Kayıt ve yedek kullanıcı silene kadar ayrı tutulur. Silme oturuma ve diğer kopyalara yayılmaz. Windows profil kaybı yedeklerin açılmasını engelleyebilir. Gerçek danışan verileri için yetkilendirme, saklama ve kurtarma politikaları ayrıca belirlenmelidir.

## v0.3.7 ortak hesaplama servisleri

Menü 21 ve 33–36 → app/services/calculations.py → app/clinical ve app/engine. Hesaplama servisi konsol, dosya ve SQLite erişiminden bağımsız çalışır. Katalogdan Item üretimi ve kayıt yönetimi ayrı kalır. [Servis kılavuzu](docs/calculations.md)

## v0.4.0 masaüstü

React ve TypeScript → Tauri calculate → app/services/desktop.py → ortak servisler. Rust sabit proje yolundaki Python yorumlayıcısını başlatır. İstek ve yanıt standart akışlardan JSON olarak geçer. Form alanları kabuk komutuna eklenmez. Her istek ayrı süreçtir. Arayüz geç gelen sonuçları yok sayar. Yerel HTTP sunucusu yalnız arayüz geliştirme modunda kullanılır. [Kılavuz](docs/desktop.md)

## v0.5.0 görsel editör

desktop/src/Editor.tsx oturum taslağını tutar. app/services/desktop_plan.py salt okunur katalogda tek okuma işlemiyle satırları kimlikten yeniden kurar. Tarif sürümü doğrulanır. PlanReport dolu öğünleri sırasıyla hesaplar. Görünüm yalnız güncel isteğin sonucunu kullanır. Veritabanı şeması aynı kalır.

## v0.6.0 geliştirme · KBH

Menü 38 ve masaüstü editörü app/services/kidney_view.py üzerinden app/clinical/kidney.py kurallarını kullanır. Günlük besin değerleri yeniden hesaplanır. Masaüstünden gelen toplamlar kullanılmaz. Bağımsız eğitim örneği, aktif vaka ve veritabanı şemasından ayrıdır. Plan değişimi eşleştirme onayını ve önceki sonucu geçersiz kılar.

## v0.6.0 geliştirme · Diyabet

Menü 39 ve desktop/src/Diabetes.tsx aynı app/services/diabetes_view.py raporunu kullanır. app/clinical/diabetes.py günlük ve öğün düzeyinde yalnız tam, birimi doğrulanmış ögeleri karşılaştırır. Masaüstü kataloğu salt okunur açar ve öğünleri yeniden hesaplar. Plan veya form değişiminde önceki rapor ve bekleyen isteğin sonucu geçersiz olur.

### Karbonhidrat sayımı

app/clinical/carb_counting.py, Line.scaled ile satır katkısını ve aynı günlük rapordaki tam toplamları kullanır. app/services/diabetes_view.py iki arayüz için aynı tabloları üretir. İleri gözlemler öğün sırasına göre doğrulanır. Masaüstü düzenlenen öğüne ait girişleri sıfırlar. Kalıcı vaka modeli ve SQLite şeması değişmez.

### İnsülin ünitesi alıştırması

Menü 39 ve desktop/src/Diabetes.tsx, mevcut gözlem satırlarını app/services/diabetes_view.py üzerinden app/clinical/insulin_exercise.py ile değerlendirir. Kapsam onayı ve yöntem denetimi Python tarafında yapılır. İ/K tahmini öğün hesabının girdisi değildir. Plan veya form değiştiğinde onay ve önceki sonuç temizlenir. SQLite ve kalıcı vaka şeması değişmedi.

## v0.6.0 Hastalıklara özgü klinik modüller

Menü 40 ve PlanReview.tsx, app/services/profile_view.py üzerinden app/clinical/plan_profiles.py kurallarını kullanır. [Klinik plan kılavuzu](docs/profiles.md) ilk örneklerin kapsamını açıklar. KBH ve diyabet akışları ayrı kalır.

## v0.7.0 Biyokimyasal değerlendirme

Menü 41 ve masaüstü Laboratuvar bölümünde raporun kendi sayısal sınırları ve isteğe bağlı iki tarih arasındaki fark değerlendirilir. Ortak Python modülü app/clinical/laboratory.py Decimal ile karşılaştırır. Aktif vakaya veya SQLite’a veri yazılmaz. Klinik eşik, tanı ve birim dönüşümü yoktur.

## v0.8.0 Gelişmiş sporcu beslenmesi

Menü 42 ve masaüstü editöründe dört antrenman yükü, ağırlığa göre günlük referanslar, kişisel hedef farkları, zamanlama, lösin ve BCAA tablosu eklendi. app/clinical/sports.py tam kapsamlı değerleri kullanır. Kullanılabilir KH eksikse toplam KH üzerinden hedef yorumu yapılmaz. Tek günlük oturum hesabı SQLite şemasını değiştirmez.

## v0.9.0 Akıllı menü optimizasyonu

Menü 43 ve masaüstü editöründe app/engine/optimization.py mevcut besin ve tariflerin kullanıcı tarafından izin verilen gramaj kombinasyonlarını karşılaştırır. Önizleme ayrı hesaplanır. Yalnız onaylanan değişiklik oturumdaki plana uygulanır. SQLite yazımı veya şema değişikliği yoktur.

## Tarihli danışan takibi

Menü 46 ve desktop/src/FollowUp.tsx, app/services/followup.py üzerinden aynı görüşme geçmişini okur. V2 ve v3 için clients.versions tek okuma işleminde danışan kimliğini, korumalı sürüm zincirini ve beklenen son sürümü doğrular. Her Case.day için son sürüm alınır ve gün sırasına dizilir. Gün bilgisi DPAPI korumalı içerikte kalır. Ayrı görüşme tablosu, şema geçişi ve otomatik veri dönüşümü yoktur.

Yeni kayıt clients.revise içinde BEGIN IMMEDIATE sonrasında güncellik tekrar sınanarak eklenir. Çakışmada eski sürüm, plan ve laboratuvar bağlantıları korunur. Başarılı kayıttan sonra yeni sürüm kimliğiyle çalışılır. Kayıt geçmişi büyüdükçe her okumada tüm vaka zincirinin çözülme maliyeti ve sürümlerde yinelenen geçmiş ağırlıkların boyutu izlenmelidir. [Kullanım ve kabul kapsamı](docs/followup.md).

## Deneysel taşınabilir yedek

[Menü 37, seçenek 10 ve masaüstü Yedekler ekranı](docs/portable-backup.md) v1, v2 ve v3 için deneysel parolalı tam yedek sunar. `portable_view` konsol girişini ve dosya yollarını, `desktop_backup` masaüstü isteklerini, `portable_v3` ortak arşiv doğrulamasını ve ayrı dosyaya geri yüklemeyi, `portable_frames` PyNaCl çağrılarını yönetir. Tauri parolayı JSON isteğiyle Python alt sürecinin standart girdisine iletir. Yalnızca kayıt sayıları, şema sürümü ve onay için içerik özeti döner. Geri yükleme önce aynı özeti arar. V1 için arşivdeki tek sürüm belirteci danışan kimliğidir, SQLite içine ek sürüm yazılmaz. V2 çalışma alanı satırı kabul etmez. V3 arşiv biçimi korundu. Her hedef özgün şeması ve hedef profilin DPAPI korumasıyla yeniden oluşturulur.

Masaüstünde `local_backups` başarılı yazmanın ardından isteğe bağlı profil kopyasını alır. Ayrı kilit altında SQLite yedek API’sini kullanır. Kaynak ve hedef doğrulanmadan önceki kopya silinmez. Yedek hatası, tamamlanan yazmanın başarısız görünmesine yol açmaz. Onaylı yazma yanıtındaki `backupWarning` arayüzde gösterilir. Teknik olaylar yalnız oturum belleğinde tutulur. Etkin dosyanın değiştirilmesi ve otomatik şema geçişi yoktur.
