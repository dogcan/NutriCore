# Danışana bağlı plan ve ölçümler

Yalnız kurgusal eğitim vakaları kullan. Uygulama sürümü v0.9.0 olarak kalır. Bu işlemler v3 danışan dosyasını gerektirir. İlk kayıtta yeni dosya v3 olarak oluşturulur. V1 ve v2 dosyaları açılabilir. [Eski dosyalar için geçiş kılavuzu](client-migration.md) ayrı bir hedef kullanır. Uygulama kendiliğinden şema yükseltmez.

## Listeleme ölçümü

29 Aralık 2026 tarihinde Windows ve Python 3.13 ile geçici profilde ölçüldü. İlk v3 kaydı normal kayıt yoluyla oluşturuldu. Kalan kurgusal danışanlar benzersiz kimlik ve tek korumalı vaka sürümüyle aynı dosyaya eklendi. Her büyüklükte üç kez masaüstü hizmetinin `list` isteği (`includeStatus=true`) ve UTF-8 JSON üretimi birlikte zamanlandı. Her yanıtta danışan sayısı doğrulandı, açılamayan kayıt sayısı sıfırdı.

| Danışan | Üç çalışma (ms) | Ortanca (ms) | Yanıt (bayt) |
|---:|---:|---:|---:|
| 100 | 46, 45, 49 | 46 | 23.322 |
| 1.000 | 531, 482, 413 | 482 | 233.922 |
| 5.000 | 2.173, 2.152, 2.251 | 2.173 | 1.173.922 |

Ölçüm sırasında testler de çalışıyordu. Dosya üretimi, Python sürecinin açılması, arayüze aktarım ve çizim süreye dahil değildir. Çok sürümlü geçmiş ve farklı donanımlarda sonuçlar değişebilir.

### Python ve SQLite iyileştirmesi

İlk ölçümden sonra aynı yöntemle değişiklik öncesi ve sonrası üçer deneme yapıldı. Tabloda ortanca süreler yer alır. Uzun geçmiş denemesinde 20 danışanın her birinde 100 vaka sürümü ve bir ek danışanda tek sürüm vardı. Her sürümün etiketi değiştirildi. Bu örnekte ölçüm sayısı arttıkça büyüyen klinik geçmiş kullanılmadı.

| Kurgusal veri | Önce (ms) | Sonra (ms) |
|---|---:|---:|
| 100 danışan | 42 | 16 |
| 1.000 danışan | 419 | 125 |
| 5.000 danışan | 2.022 | 603 |
| 21 danışan, 2.001 sürüm | 764 | 221 |

Paketli Python ile ayrı bir denemede eski ve yeni paketler aynı geçici 5.000 danışanlık dosyayı üçer kez açtı. Altı JSON yanıtı bayt düzeyinde eşleşti. Süreç başlatma, modül yükleme ve standart çıktı okuma dahil ortanca süre 2.749 ms'den 1.401 ms'ye indi. Tauri ve ekran çizimi bu süreye dahil değildir. İlk yeni süreç 2.325 ms sürdü. Makine yükü ve disk önbelleği sonuçları etkileyebilir.

200 satırlık plan denemesinde on öğünün her birinde aynı kayıtlı tarif satırı 20 kez kullanıldı. Python işlemi içinde plan çözümleme, hesaplama ve JSON üretiminin beş çalışmadaki ortancası 5,6 ms idi. Enerji, kısmi protein, gerçek sıfır ve eksik değer denetlendi. Bu ölçüm farklı tariflerle katalog arama maliyetini kapsamaz.

29 Aralık 2026 tarihinde geçici SQLite kataloğunda 200 farklı kurgusal besinle beşer deneme yapıldı. Büyük planda on öğünün her birinde 20 farklı besin, her satırda 10 g kullanıldı. Tek satırlık kontrol aynı kataloğun ilk besinini kullandı.

| Ölçüm | Ortanca (ms) | En kısa–en uzun (ms) |
|---|---:|---:|
| Açık Python sürecinde 200 satır, katalog okuma, hesaplama ve JSON üretimi | 27,8 | 25,6–41,2 |
| Her istekte paketli Python açılışı ve JSON alışverişi dahil 200 satır | 808,9 | 786,6–814,6 |
| Aynı süreç koşullarında tek satır | 810,2 | 791,8–847,6 |

Paketli süreçte her yanıt aynı isteğin açık Python sürecindeki sonucuyla eşleşti. Tek satır ve 200 satır süreleri örtüştü. Süreç başlatma ve modül yükleme maliyetleri ayrı ölçülmedi. Tauri ve ekran çizimi bu ölçümlerin dışında kaldı.

İlk satırı tekrarlamak için AGENTS.md içindeki korumalı pytest komutunun argümanlarına `-s` ve `tests/test_plan_performance.py` ekle. Test öğün ve gün toplamlarını, kısmi proteini, sıfır sodyumu ve eksik yağ değerini denetler. Süre için geçme sınırı yoktur.

### Deneme paketinde modül yükleme süresi

29 Aralık 2026 tarihinde aynı geçici paket kopyasında, 200 satırlık istekle önce önbelleksiz, sonra önceden derlenmiş modüllerle beşer yeni Python süreci çalıştırıldı. Aşağıdaki süreler bağımsız ortancalardır. Toplam süreye SQLite yol denetimi, süreç kapanışı ve yanıtın üst süreçte okunması da dahildir.

| Aşama | Önce (ms) | Sonra (ms) |
|---|---:|---:|
| Süreç başlatmadan ilk Python zaman damgasına kadar | 26,9 | 26,0 |
| Desktop modülünün bağımlılıklarıyla yüklenmesi | 587,0 | 304,4 |
| İsteğin okunması, plan işlemleri ve JSON yanıtının yazılması | 58,4 | 51,0 |
| Toplam | 798,0 | 445,0 |

On yanıt da açık süreçteki referansla eşleşti. Bu yerel ölçüm kurulu arayüzü kapsamaz. `prototypes/prepare_trial.py` paket oluştururken `trial_cache.py` ile yüklenen modülleri derler. Python kaynakları korunur. Python `-B` ile çalışırken yeni önbellek yazmaz, mevcut derlenmiş dosyaları kaynak özeti eşleşirse kullanır. Deneme kopyasında önbellek yaklaşık 4,6 MB yer kapladı.

### Masaüstü liste çizimi

Kayıtlar ekranı 50 satırlık sayfalar gösterir. Arama tüm açılabilen kayıtlarda çalışır. Aramayı değiştirince veya temizleyince ilk sayfa açılır. Arama için etiket, tarih ve kısa kimlik metinleri liste değiştiğinde hazırlanır.

29 Aralık 2026 yerel Edge denemesinde kurgusal kayıt dizisi önceden belleğe alındı. Kayıtlar düğmesine basılmasından ve tek sonuç veren arama girdisinden sonra iki tarayıcı çizim döngüsü beklendi. Üç denemenin ortanca süreleri aşağıdadır. Python, SQLite ve masaüstü iletişim süresi dahil değildir. Sonuçlar yerel ölçümlerdir.

| Kayıt | Liste önce (ms) | Liste sonra (ms) | Arama önce (ms) | Arama sonra (ms) |
|---:|---:|---:|---:|---:|
| 100 | 16 | 14 | 13 | 13 |
| 1.000 | 80 | 14 | 15 | 14 |
| 5.000 | 394 | 24 | 51 | 11 |

## Konsol

1. Menü 37 → 2 ile kayıtlı danışanı aç. Yeni vaka için v3 dosyasında 37 → 7 ile ilk kaydı oluştur. Vaka düzenlendiğinde 37 → 8 ile güncelle. Ayrı kopya kaydetmek mevcut oturumun sahibini değiştirmez.
2. Menü 33 ile öğün hazırla. **44 → 5** tek öğünü saklar. **44 → 2** ile bu kaydı seçince Menü 33 taslağına alabilirsin. **34 → 2** ile öğünün bir kopyasını günlük plana ekle.
3. **44 → 1** tarih ve başlıkla günlük plan oluşturur. Aynı tarihte birden çok plan olabilir. Açık planı başka bir tarihe kopyalamak için yine 1 kullan. Her kopya ayrı bir seri başlatır. Menü 21 tercihleri varsa onayla hesaplanan hedefleri de plana ekleyebilirsin.
4. **44 → 2** seçilen planı açar. **44 → 8** açık taslağı değiştirmeden kaydı ve varsa saklanan hedefleri gösterir. Menü 35 güncel vaka tercihlerini kullanmaya devam eder.
5. Düzenleme, değişim veya optimizasyon sonrasında **44 → 3** aynı plana yeni sürüm ekler. **44 → 4** eski bir sürümü yeni kayıt olarak geri getirir. Geçmiş sürümler korunur.
6. **44 → 9** kayıtlı planın besinlerini ve standart tariflerini güncel katalogla yeniden hesaplar. Sonucu incele ve taslağa aktarmayı onayla. Kayıt için ayrıca 1 veya 3 seç. Ayrıntılı pişirme senaryolarını Menü 33 ile yeniden doğrula.
7. **45** danışanın ölçüm geçmişini gösterir. Yeni ölçümde önceki kaydı seçebilir ve karşılaştırılabilirliği onaylayabilirsin. Test, laboratuvar/yöntem, birim ve örnek koşulları eşleşmeli. Önceki tarih daha eski olmalı. [Ölçüm kapsamı](laboratory.md) geçerlidir. Menü 41 bağımsız eğitim örneğidir.

## Masaüstü

Kayıtlar bölümünden v3 danışanını aç. Menü editöründeki plan arşivi yalnız o danışanın planlarını, tek öğünlerini ve taslaklarını gösterir. Seçilen tek öğün bir öğünlük plan olarak açılır. **Ayrı plan kaydet** yeni seri oluşturur. **Yeni sürüm kaydet** açık planın tarihi aynı kaldığında kullanılabilir. **Eski sürümü geri yükle** önceki sürümün içeriğini yeni sürüm olarak ekler. **Güncel katalogla aç** yeniden hesaplama içindir. Eski içeriği doğrudan görmek için **Seçileni aç** kullan.

Plan ve sürüm kayıtlarında yalnız dolu öğünler saklanır. Masaüstü taslakları boş öğünlerin adını, saatini ve sırasını da korur. Plan açıldığında bağlı klinik formlar ve önizlemeler sıfırlanır. Önceden saklanmış satırlarda Python kaynak değerleri danışanın şifreli kaydından okur. Miktar değişmedikçe özgün porsiyon ve hassasiyet korunur. Gram düzenlemek o satırı net grama çevirir.

Laboratuvar bölümünde **Ölçümü bu danışana kaydet** seçimini yap ve kaydı onayla. Geçmişten karşılaştırmak için önceki ölçüm bölümünü genişlet. Oturum tablosunu temizlemek kayıt geçmişini silmez.

### Haftalık menü arşivi

[Yedi günü kaydet](desktop.md#haftayı-kaydetme-ve-yeniden-açma) yedi bağımsız günlük plan serisi başlatır. Python, güncel vaka sürümünü SQLite yazma kilidini aldıktan sonra yeniden denetler. Tüm satırlar aynı işlemde eklenir. Hata veya süre aşımında işlem geri alınır. İsteğe bağlı günlük profil yedeklemesi başarılı eklemenin ardından bir kez çağrılır.

V3 tablo yapısı ve korumalı kayıt biçimi değişmedi. İlk sürümlerin danışanı, vaka sürümü, tam UTC kayıt zamanı ve başlığı aynıdır. Tarihler ardışıktır. Hedefleri aynı olan planlarda sürüm notları **Haftalık menü · 1/7** ile **Haftalık menü · 7/7** arasındadır. Bu notlarla kaydedilmiş eski haftalarda hedef eşitliği denetimi sürer.

Günlük hedef değerleri farklıysa yedi notun her birine **· Tarihe özel hedefler** eklenir. Dört ögenin sırası ve birimleri her gün aynı kalır. Her plan kendi karşılaştırma aralıklarını taşır. Zorunluluk ve tekrar ayarları aramaya özgüdür. Önceki uygulama sürümleri bu notları taşıyan planları tek tek açabilir. Eksik veya tutarsız bir grup haftalık görünümde açılmaz. Aynı tarihteki başka bir plan eksik günün yerine kullanılmaz.

Tek danışan yedeği yeni kimliklere taşındığında ve parolalı yedek ayrı bir dizine açıldığında hafta kayıtlı günlerden yeniden kurulur. Besin değerleri, tarif bileşenleri, hazırlama biçimi ve net gramlar kayıttan gelir. Sayısal toplamlar mevcut hesap motoruyla üretilir.

## Taslak kurtarma

- Otomatik kayıt varsayılan olarak kapalıdır. Konsolda **44 → 6** dolu günlük planı saklar. Masaüstünde **Taslağı sakla** ile henüz besin eklenmemiş bir öğün düzenini de kaydedebilirsin. Öğün adı gereklidir, saat boş bırakılabilir. Yeni oturumda danışanı açıp arşivde **Taslaklar** görünümünden kaydı seç ve **Seçileni aç** düğmesini kullan.
- Boş öğünler hesaplamaya girmez. Tamamen boş taslağın gün toplamı yoktur. Konsol boş öğünleri listeler, düzenleme için yalnız dolu öğünleri alır ve özgün karma taslağı korur.
- Boş öğün içeren taslaklar v3 yedeklerine girer. Eski uygulama paketleri böyle bir kaydın bulunduğu arşivi açamayabilir. İlk kullanımdan önce tam yedek al ve aynı dosyayla çalışan tüm uygulamaları güncelle.
- **44 → 7** etkinse 34, 36 veya 43 menüsünden normal dönüşte değişmiş dolu günlük plan saklanır. Masaüstünde **Otomatik taslak** etkinse düzenlemeden yaklaşık 1,4 saniye sonra kayıt denenir. Kaydın tamamlandığını kontrol et. Son başarılı kayıttan sonraki değişiklikler kaybolabilir.
- Taslak resmî plan geçmişine sürüm eklemez. İlgili taslak plan olarak kaydedildiğinde aynı SQL işleminde temizlenir. Hata halinde önceki kayıt korunur. Kaydedilmemiş vaka, laboratuvar formu ve klinik form girdileri otomatik menü taslağına dahil değildir.
- Başka bir oturum daha yeni plan sürümü kaydettiyse eski sürümden güncelleme reddedilir. Düzenlemeleri yeni plan olarak saklayabilirsin. Vaka sürümü değişmişse yeniden açmadan önce açık çalışmayı kontrol et. Birleştirme otomatik değildir.

## Saklama sınırları

Plan günü ile UTC kayıt zamanı ayrı tutulur. Geçmiş hesaplar kaydedilmiş değerler üzerinden mevcut Python motoruyla üretilir. Eski hesap motorunun çalıştırılabilir kopyası tutulmaz. Eksik katkı ve sıfır ayrımı korunur. Klinik sonuç, tanı veya tedavi önerisi üretilmez.

V3 tek danışan yedeği bütün vaka sürümlerini ve ilişkili çalışma kayıtlarını içerir. **37 → 9** bu geçmişi yeni kimliklere aktarır. **37 → 4** yalnız son vakayı oturuma alır. **37 → 5** ilgili danışanı tüm sürüm, plan, taslak ve ölçümleriyle birlikte siler. Yedekler ayrıca yönetilir.

## Uzun geçmiş denemesi · 28 Aralık 2026

`tests/test_workspace.py::test_long_history_round_trip` geçici v3 dosyasında aynı etiketli iki kurgusal danışan kullanır. Birinde 100 ardışık görüşme, her görüşmede tek öğünlü bir planın dokuz sürümü ve bir laboratuvar sonucu bulunur. Diğer danışanın arşivi boştur. Görüşmeler geçmiş ağırlıkları da taşır.

Windows üzerinde üç ayrı test çalışmasında yaklaşık 2,5 MiB SQLite dosyalarıyla ölçülen Python servis süreleri aşağıdadır. Test verisi üretimi ölçüm dışındadır.

| İşlem | Ortanca (s) | En kısa–en uzun (s) |
|---|---:|---:|
| Gelişim raporu | 0,586 | 0,565–0,610 |
| Doğrulamalı yedekleme | 1,160 | 1,117–1,165 |
| Yeni dosyaya geri yükleme | 1,159 | 1,135–1,216 |
| Geri yüklenen 1.000 arşiv kaydını okuma | 0,553 | 0,549–0,579 |
| Geri yüklenen rapor | 0,547 | 0,534–0,554 |

Rapor her tarihte dokuzuncu plan sürümünü ve ilgili laboratuvar sonucunu gösterdi. Geri yüklemeden sonra 100 vaka sürümü ve 1.000 arşiv kaydı oluşturulan nesnelerle, rapor ise ilk raporla karşılaştırıldı. Üç denemede de eşleştiler.

Süreleri yeniden görmek için AGENTS.md içindeki korumalı test komutunun pytest argümanlarına `-s` ve `tests/test_workspace.py::test_long_history_round_trip` ekle. Süreler yerel ölçümdür. Test başarı ölçütü veri bütünlüğüdür. Büyük öğünler, arayüz çizimi, PDF üretimi ve farklı Windows profiline kurtarma bu denemeye dahil değildir.
