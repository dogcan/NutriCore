# Ortak hesaplama servisleri

Python arayüzü app/services/calculations.py içindedir. Hesaplama için veritabanını açmaz ve kullanıcıdan girdi istemez. Arayüz, birimleri ve eksik değerleri sunarken korur. Yeni klinik eşik eklenmedi.

| Çağrı | Sonuç |
|---|---|
| body_summary(case) | Yuvarlanmamış BKİ ve mevcut sınıflama |
| meal_report(lines) | Öğün toplamı, 100 gram değerleri ve satır katkıları |
| PlanReport(entries) | Öğünlerin anlık kopyası ve günlük toplamlar |
| report.compare_targets(targets) | Elle girilmiş veya doğrulanmış hedeflere göre fark ve oran |
| report.compare_case(case, preferences, stress=stress) | Menü 21 uygunluk ve stres kontrolleriyle hedef karşılaştırması |
| report.preview(meal, row, target, code) | Aday plan, yeni satır ve günlük farklar |

Örnek kullanımda entries günlük plandaki Entry nesnelerini, alternative katalogdan yüklenmiş bir Item nesnesini temsil eder.

```python
from app.services.calculations import PlanReport

report = PlanReport(entries)
preview = report.preview(0, 0, alternative, "protein")
for change in preview.differences:
    print(change.nutrient.name, change.difference, change.nutrient.unit)
```

İndeksler sıfırdan başlar. code verilmezse klasik değişim grubu kullanılır. Eksik veya kısmi değerlerle fark üretilmez. Kullanıcı onayından sonra arayüz preview.plan.entries ile oturum planını güncelleyebilir. Girdi değiştiğinde raporu yeniden oluştur. Plan vakadan bağımsız olduğu için vaka karşılaştırması öncesi eşleşmeyi doğrula.
