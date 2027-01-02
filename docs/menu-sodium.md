# Otomatik menü araştırması · Sodyum

30 Aralık 2026 · A0 · İlk kaynak taraması ve bağımsız hesap tasarımı. Dış uzman incelemesi bekleniyor. Üretimde etkin hastalık kuralı yok.

## Kaynak ve kapsam

- **NA-01 v1** · WHO, [Guideline: Sodium Intake for Adults and Children](https://www.who.int/publications/i/item/9789241504836), 2012, [Recommendations and remarks](https://www.ncbi.nlm.nih.gov/sites/books/NBK133292/), ilk yetişkin önerisi ve ilk kapsam notu. Yetişkinler için toplam günlük sodyum referansı 2 g'ın altında, yani **< 2000 mg**. Hipertansiyon tanısına özgü bir eşik değildir. Hastalık veya ilaçla ilişkili hiponatremi ya da akut su birikimi riski ve hekim gözetiminde diyet gerektiren durumlar kapsam dışında. Kaynak, kişisel hedef atamak için tek başına kullanılmayacak.
- **NA-02 v1** · WHO, [Sodium reduction](https://www.who.int/news-room/fact-sheets/detail/sodium-reduction), 11 Mayıs 2026, tuz ve sodyum eşdeğerleri. Standart tuz için yaklaşık 400 mg sodyum/g. Farklı bileşimli ikamelerde bu katsayıyı kullanma. Kaynakların kontrol tarihi 30 Aralık 2026. WHO yayın sayfasında ayrıca bir corrigendum kaydı bulunamadı. Bu tarama tüm düzeltmelerin dışlandığı anlamına gelmez.
- **NA-03 v1** · Kişisel sınır, kaynağı, birimi, karşılaştırma işareti, geçerlilik tarihi ve vaka sürümüyle birlikte uzman girdisidir. Uzman hedefi verilmemişse WHO referansı otomatik olarak bağlayıcı hale gelmez. Kurgusal örneklerdeki sayılar klinik öneri değildir.

## Uygulama envanteri

| Bileşen | Mevcut davranış | Üretim için karar |
|---|---|---|
| [Profil incelemesi](../app/clinical/plan_profiles.py) | 20–120 tam yaş, kapsam, profil ve gün onayı. Ek tuz zorunlu. Referans ve isteğe bağlı kişisel sınır açık üst sınır | Bilgi amaçlı. Yaş aralığı ürün sınırı. Ek tuzun kökeni ve dışlamalar bağımsız doğrulanmadan otomatik seçim yok |
| [Mineral dönüşümü](../app/engine/minerals.py) | Tuz eşdeğeri ve sodyum dönüşümü | Katsayı için mevcut hesap örnekleri kullanılabilir. Bileşimin uygunluğu ayrıca doğrulanır |
| [Gramaj optimizasyonu](../app/engine/optimization.py) | Plan sodyumunu kullanıcı üst sınırıyla ≤ karşılaştırır. Profildeki ek tuzu almaz | Açık sınırla veya ek tuzlu günlük hesapla doğrudan eşitleme |
| [Gün hesabı](../app/engine/daily.py) | Bilinen katkı ve tam toplam ayrılır | Yalnız uygun birimdeki tam toplam denetime girer |
| [Laboratuvar](../app/clinical/laboratory.py) | Ayrı değerlendirme | Laboratuvar sonucundan profil veya günlük hedef çıkarma |

İlk araştırma yalnız kapsamı teyit edilmiş kurgusal yetişkinler içindir. Uygulamadaki gebelik, emzirme, akut durum ve ek gereksinim dışlamaları WHO metninden daha dardır. Otomatik üretim öncesi kayıtlı içerik, tarifte zaten sayılan tuz ve yalnız dışarıdan eklenen tuz ayrılmalı. Bir katkı iki kez sayılmamalı. Ayrım bilinmiyorsa doğrulama durmalı.

## Koddan önce belirlenen örnekler

Günlük toplam için tam plan sodyumuna yalnız plan dışında kalan standart tuzun gramı × 400 mg/g eklenir. Karşılaştırma yuvarlamadan yapılır.

| Örnek | Kurgusal girdi | Bağımsız beklenti |
|---|---|---|
| S1 | 1500 mg + 1,25 g dış tuz | 1500 + 500 = 2000 mg. < 2000 sağlanmaz, ≤ 2000 sağlanır |
| S2 | 1999,99 mg + açıkça 0 g | 1999,99 mg. Açık sınırın altında |
| S3 | 1200 mg + boş ek tuz alanı | Toplam belirsiz. Sıfır varsayılmaz |
| S4 | 600 mg ve sodyumu bilinmeyen tarif | Bilinen katkı 600 mg, günlük karşılaştırma yok |
| S5 | 1,5 g olarak işaretlenmiş na alanı, beklenen mg | Birim hatası. Sayı mg olarak okunmaz |
| S6 | Kurgusal X ≥ 8 ve X < 8 | Kesişim boş. İki kuralın kimliği gösterilir |
| S7 | 1600 mg içinde tarif tuzu sayılmış, dışarıdan eklenen 0 g | Toplam 1600 mg. Tarifteki tuzu yeniden ekleme |

## Küçük katalog ve tam tarama referansı

Üç ayrı öğünün her birinde iki kurgusal seçenek var. A besini 100 g başına 1 birim, B tarifi 100 g pişmiş verimde 3 birim X içerir. İzinli net miktarlar 100 ve 200 g. Her öğünde olası katkılar 1, 2, 3 ve 6. Bu değerler klinik eşik değildir. Kaynak kodu, besin veya tarif kimliği, tarif sürümü, bileşen kaynağı, net temel ve miktar saklanır.

Günlük X tam 6 istendiğinde 4³ = 64 adaydan yalnız (1,2,3) dizisinin altı permütasyonu ve (2,2,2) geçer. 57 aday elenir. İlk öğün 1'e kilitlenince 16 adaydan 2'si kalır. B'nin zorunlu değeri eksikse B içeren 56 aday doğrulanamaz. Kalan 8 adaydan yalnız (2,2,2) geçer. Sıfır sonuç ile tamamlanmamış arama ayrılır.

Bu örnekler yazılım kontrolü içindir. Bilimsel inceleme, dış uzman onayı, gerçek içerik ve alerjen doğrulaması henüz tamamlanmadı.

## S8 · Üç öğünlü kurgusal üretim denemesi

Proje kökünde PowerShell ile `.\.venv\Scripts\python.exe -B -m prototypes.sodium_menu` çalıştır. [Örnek](../prototypes/sodium_menu.py) yalnız bellekteki A–G kodlarını kullanır. SQLite bağlantısı açmaz, dosya yazmaz, kişisel veri istemez. Sayılar aritmetik sınama girdileridir. Kodlar gerçek besinleri temsil etmez. Enerji, diğer besin ögeleri, alerjenler ve klinik uygunluk değerlendirilmez.

| Öğün | Kurgusal seçeneklerin sodyum miktarları |
|---|---|
| Sabah | A 300 mg, B 500 mg |
| Öğle | C 400 mg, D 600 mg |
| Akşam | E 500 mg, F 700 mg, G bilinmiyor |

[Kapsam kontrolü](../app/clinical/menu_sodium.py) kişisel sınırın kaynak beyanını, onayını, gününü ve danışan ile vaka sürümü eşleşmesini arar. Bunlar örnekte kurgusal onaylardır. Gerçek uzman kimliği veya kaynağın doğruluğu denetlenmez. Yalnız standart tuzun planda yer almayan miktarı kabul edilir. Tarifte sayılan tuzu bu alana ekleme. Bu ayrım kullanıcı beyanına dayanır. Girdi bilinmiyorsa sıfır girme. İkinci bir sodyum kuralı veya sıralama hedefi desteklenmez.

Kurgusal sınır < 2000 mg ve dış tuz 1 g seçildiğinde, [deneme servisi](../app/services/menu_sodium.py) besinler için < 1600 mg kullanır. En düşük toplam A+C+E ve dış katkıyla 300+400+500+400 = 1600 mg olur. G içeren dört aday eksiktir. Kalan sekiz adayın toplamları 1600 (bir), 1800 (üç), 2000 (üç) ve 2200 mg (bir) olur. Açık sınırda dört, kapalı sınırda yedi farklı aday geçer. En fazla üçü gösterilir. Sıralama hedefi verilmediğinden sıra kimliklere dayanır.

Gösterilen her adayda kesirle hesaplanan besin katkısına dış katkı bir kez eklenir. Sonuç özgün sınır ve işaretle tekrar karşılaştırılır. [Testler](../tests/test_menu_sodium.py) eşitliği, ek tuzun sıfır veya eksik olmasını, doğrulanmayan beyanları, kilitli öğünü ve ek zorunlu öge eksikliğini kapsar. Örnek salt okunurdur. Masaüstüne uygulama veya kalıcı kayıt yoktur.

## S33 · Günlük editör denemesi

31 Aralık 2026 · [Günlük aramada](desktop.md#günlük-sodyum-denemesi) S8 ile aynı kapsam ve hesap kullanılır. NA-01 için [WHO 2012, kapsam notu](https://www.ncbi.nlm.nih.gov/sites/books/NBK133292/) ve NA-02 için [WHO, 11 Mayıs 2026, Sodium and salt converter](https://www.who.int/news-room/fact-sheets/detail/sodium-reduction) tekrar kontrol edildi. Standart tuz için 400 mg/g yaklaşık dönüşüm kullanılır. Gebelik ve emzirme dahil bazı durumları dışarıda tutmak NutriCore denemesinin ek kısıtıdır. WHO referansı arama sınırı olarak atanmaz.

NA-03 girdisi yalnız açık v3 vaka sürümü ve plan günü için beyan edilen kurgusal üst sınırdır. Kayıtlı yaş kullanılır. Uzman kimliği, beyan edilen kaynak, ürün bileşimi, ek tuzun tarifte sayılıp sayılmadığı ve dışlamaların doğruluğu otomatik olarak doğrulanamaz. Yeni klinik eşik veya tanı kuralı yoktur. Editöre uygulandıktan sonra standart günlük hesap yalnız plan satırlarını toplar.

[Bağımsız aritmetik kontroller](../tests/test_desktop_menu.py) S1 eşitliğini, tarifteki katkıyı, eksik ve sıfır sodyumu, yuvarlamayı ve üç öğünlü örnekte tüm miktar birleşimlerini kapsar. Sodyum için 0,99999 mg ekranda yaklaşık 1 mg görünse de < 1 mg sınamasını geçer. 1,00001 mg geçmez. Sıfırdan büyük ve 0,0001 mg altındaki değerler ayrı gösterilir. Bu sayılar yalnız yazılım hassasiyetini sınar. Dış uzman incelemesi açık kalır.

## S34 · Yedi günlük kurgusal deneme

31 Aralık 2026 · [Haftalık arama](desktop.md#haftada-günlük-sodyum-sınırları) S33 hesabını yedi ayrı tarihe uygular. Aynı vaka için her günün beyanı ayrı zorunludur. Tek bir günün sınırını haftaya yayma veya haftalık ortalama ile karar verme yoktur. NA-01–03 kapsamı değişmedi.

Örnek olarak bir gün 1,25 g dış tuz ve < 1.300 mg, diğer gün 1,5 g dış tuz ve < 1.400 mg beyan edilsin. İki günde de besinler için < 800 mg kalır. Aynı 752 mg besin katkısı ilk gün 1.252 mg, diğer gün 1.352 mg toplam verir. Aday araması paylaşılabilir. Son kontrol ve kaynak her tarih için ayrıdır. Bu değerler klinik hedef önerisi değildir.

## A4 bağımsız inceleme durumu

2 Ocak 2027 · [S55 kural envanteri](menu-rules.md) ve [S56 doğrulama dosyası](menu-sodium-validation.md) kaynak karşılaştırmasını, 16 sabit örneği, tarif ve editör denemelerini bir araya getirir. Aşağıdaki dış inceleme adımları için karar alanları S56 dosyasındadır.

1 Ocak 2027 · S42 sırasında [S1–S7 örnekleri](#koddan-önce-belirlenen-örnekler) bellekte, kurgusal girdilerle önceden yazılmış beklentilere karşı çalıştırıldı. S1 ve S2 eşitlik ile sınıra yakın değeri, S3 boş beyanı, S4 eksik tarif katkısını, S5 birim hatasını, S6 çelişen kural kimliklerini ve S7 tarif katkısının tek kez sayılmasını doğruladı. Yedi örnekte de beklenen yazılım davranışı görüldü.

[Masaüstü için ek test](../tests/test_desktop_menu.py) geçici katalogda iki öğünün dokuz birleşimini karşılaştırır. Beş birleşimde katkı bilinmez. Kalan dört toplam 2000, 2001, 2001 ve 2002 mg'dır. Kurgusal < 2001 mg sınırında yalnız tekrarlı gün kalır. ≤ 2001 mg sınırında iki tekrarsız gün de geçer. Çeşitlilik yalnız sınırı geçen adayları sıralar. İşaret değişince eski önizleme kullanılamaz.

| Bağımsız incelemede açık iş | Kaydedilecek kanıt |
|---|---|
| NA-01 ve NA-02 kaynaklarını, düzeltmelerini ve kapsamını incelemek | Değerlendiren, tarih, kaynak sürümü, kapsam ve dışlama kararları |
| NA-03 girdisinin kaynağını, gününü ve vaka eşleşmesini incelemek | Eksik veya geçersiz beyanda beklenen durma kararı ve gözlenen davranış |
| Örnekleri dışarıdan yeniden hesaplamak ve editör akışını incelemek | Bağımsız hesaplar, sapmalar, düzeltmeler, tekrar deneme ve kabul kararı |

Dış uzman değerlendirmesi kaydedilmedi. A4 açık kalır. Bu kontroller kaynakların klinik geçerliliğini veya sodyum ve toplam karbonhidrat profillerinin birlikte kullanımını doğrulamaz.
