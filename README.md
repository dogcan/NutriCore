# NutriCore

![Sürüm](https://img.shields.io/badge/sürüm-v0.3.2-087F5B)
![Python](https://img.shields.io/badge/Python-3.13-3776AB)
![Arayüz](https://img.shields.io/badge/arayüz-Türkçe%20konsol-475569)

NutriCore, beslenme ve diyetetik eğitimi için geliştirilen yerel bir Python uygulamasıdır. Kurgusal vakalarda beslenme değerlendirmesi yapabilir, USDA verileriyle tarifleri ve tek bir öğünü analiz edebilirsin.

[Öğün kılavuzu](docs/meal.md) · [Bilimsel standartlar](SCIENTIFIC_STANDARDS.md) · [Mimari](ARCHITECTURE.md) · [Sürüm geçmişi](CHANGELOG.md) · [Yol haritası](ROADMAP.md)

> **Kullanım sınırı**
>
> NutriCore bağımsız klinik doğrulamadan geçmedi. Yalnızca kurgusal veriler kullan. Sonuçları tanı veya tedavi kararlarında kullanma.

## v0.3.2 ile öğün analizi

**Menü 33** üzerinden besinleri, kayıtlı tarifleri ve pişirme sonrası hesaplanan porsiyonları aynı öğüne ekleyebilirsin. Miktarı değiştirdiğinde toplamlar ve 100 g karşılıkları yeniden hesaplanır.

Aşağıdaki örnek, 50 g haşlanmış yumurta, 150 g kabuklu elma ve 275 g mercimek çorbasıyla otomatik testlerde doğrulandı. Çorba için Menü 28'deki ders tarifi kullanıldı.

| Besin ögesi | Öğün toplamı (475 g) | 100 g | Tam verili satır |
|---|---:|---:|---:|
| Enerji | 314,43 kcal | 66,20 kcal | 3/3 |
| Protein | 15,20 g | 3,20 g | 3/3 |
| Su | ≥165,65 g | ≥34,87 g | 2/3 |
| Kullanılabilir karbonhidrat | — | — | 0/3 |

Çorbanın son su miktarı bilinmediği için **≥** yalnızca bilinen katkıyı gösterir. **—** hiçbir katkının hesaplanamadığı anlamına gelir. Kapsam, tam veri bulunan öğün satırlarının oranıdır. Eksik veriler sıfır sayılmaz.

## Windows'ta kurulum

Git ve Python 3.13 kurulu bir bilgisayarda PowerShell'i aç.

```powershell
git clone https://github.com/dogcan/NutriCore.git
cd NutriCore
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Sonraki açılışlarda proje dizininde yalnızca son komutu çalıştırman yeterli.

## İlk öğününü oluştur

1. **23 → 1** ile depodaki USDA SR Legacy arşivini yerel kataloğa aktar.
2. İstersen **26 → 1** ile ek besin ögelerini, **27 → 1** ile ev ölçülerini yükle.
3. **33 → 1** ile besin ekle. Haşlanmış yumurta için `173424` yaz, ölçü olarak `0` seç ve `50` gram gir.
4. Aynı işlemi kabuklu elma için `171688` ve `150` gramla tekrarla. **33 → 6** tüm ögeleri ve satır katkılarını gösterir.

Öğün için vaka açman gerekmez. **Taslak vaka değiştirince de korunur.** Başka bir vaka için kullanmadan önce **33 → 7** ile temizle. Program kapandığında vaka ve öğün taslağı silinir. Katalog, yerel ölçüler ve kaydedilmiş tarifler SQLite dosyasında kalır.

## Uygulamada neler var?

| Menü | İşlev |
|---|---|
| 1–11 | Vaka yönetimi, anamnez, BKİ, çevre ölçümleri, ağırlık geçmişi, vücut kompozisyonu ve kaynaklar |
| 12–21 | Enerji denklemleri, aktivite, hedef senaryoları, klinik stres kontrolleri, makrolar, protein, sıvı, mineraller ve vaka raporu |
| 22–27 | Besin kataloğu, Türkçe arama, karşılaştırma, aminoasit özeti ve porsiyonlar |
| 28–32 | Tarifler, ev ve toplu beslenme kartları, USDA eşleştirmeleri, [pişirme](docs/cooking.md) ve [su-yağ dengesi](docs/balance.md) |
| 33 | Tek öğün analizi, miktar düzenleme ve eksik veri kapsamı |

GLIM kapsamında istemsiz ağırlık kaybı, EWGSOP2 kapsamında kavrama kuvveti ve kas kütlesi indeksi karşılaştırılır. Bunlar ilgili değerlendirmelerin yalnızca belirli bileşenleridir.

## Veri ve geliştirme

- **Katalog** · USDA FoodData Central SR Legacy, Nisan 2018. Tam aktarımda 7.793 besin, 81 öge tanımı ve 14.431 porsiyon kaydı bulunur. Her besinde her öge mevcut değildir. Türkçe arama 171 kayıt için öneri içerir.
- **Yerel depolama** · Windows'ta `%LOCALAPPDATA%\NutriCore\foods.sqlite3`. Menü 33 kataloğu salt okunur açar. Mevcut katalogla bu sürüme geçmek için veritabanını sıfırlama.
- **Kod** · Pydantic modelleri, Decimal hesaplamaları, SQLite ve pytest. [Mimari belgesi](ARCHITECTURE.md) paketlerin görevlerini ve şema geçişini açıklar.
- **Testler** · v0.3.2 sürüm kontrolünde 868 test geçti. [Yalıtılmış PowerShell komutu](AGENTS.md#güvenli-test) geçici veritabanları kullanır. Yazılım testleri klinik doğrulamadan ayrı değerlendirilir.

## Sıradaki sürüm

**v0.3.3** için birden fazla öğünü tek bir günlük planda birleştirmek ve gün toplamlarını eksik veri kapsamıyla göstermek planlanıyor. Hedeflerle karşılaştırma v0.3.4, kalıcı danışan kayıtları v0.3.6 ve ilk grafik arayüz v0.4.0 kapsamındadır.

## Geliştirici

[Mehmet Doğcan Gündeş](https://github.com/dogcan) · İstanbul Gelişim Üniversitesi, Beslenme ve Diyetetik
