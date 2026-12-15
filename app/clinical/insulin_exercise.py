"""Fictional unit arithmetic only. No correction, device setting or dosing advice."""
from dataclasses import dataclass
from decimal import Decimal

from app.engine.macros import number

METHODS = {"injection": "Kalem veya enjektör", "pump": "Manuel pompa",
           "auto": "Otomatik insülin iletimi (AID)"}
TYPES = {"rapid": "Hızlı etkili öğün insülini",
         "combined": "Uzun etkili bazal + hızlı etkili öğün insülini",
         "long": "Yalnız uzun etkili bazal", "regular": "Kısa etkili (regüler)",
         "mixed": "Hazır karışım", "unknown": "Diğer veya bilinmiyor"}
CONFIRM = ("Yalnız kurgusal alıştırma. 24 saatlik toplamı ve girilen öğün oranlarını "
           "örnekle doğruladım. Sonuçları tedavide kullanmayacağım.")
WARNING = ("Uygulama dozu değildir. Aktif insülin, glukoz eğilimi, aktivite ve düzeltme "
           "hesaba katılmaz. Enjeksiyon veya pompa ayarı için kullanma.")
# UCSF Diabetes Teaching Center, Calculating Insulin Dose, Rule of 500.
RULE = Decimal(500)


@dataclass(frozen=True)
class Exercise:
    total: Decimal
    estimate: Decimal | None
    rows: tuple
    notice: str


def calculate(settings, counts):
    if not isinstance(settings, dict) or settings.get("confirmed") is not True:
        raise ValueError("İnsülin alıştırması için kurgusal kapsamı doğrula.")
    method, kind = settings.get("method"), settings.get("kind")
    if method not in METHODS or kind not in TYPES:
        raise ValueError("Uygulama yöntemi ve insülin türü seç.")
    try:
        total = number(settings.get("total"))
        if total <= 0:
            raise ValueError
    except ValueError:
        raise ValueError("24 saatlik toplamı pozitif ünite olarak en çok iki ondalıkla gir.") from None
    if method == "auto":
        return Exercise(total, None, (), "Otomatik sistem için oran veya öğün ünitesi hesaplanmaz.")
    if method == "pump" and kind != "rapid":
        return Exercise(total, None, (), "Manuel pompa örneği yalnız hızlı etkili insülini kapsar.")
    if kind not in ("rapid", "combined"):
        return Exercise(total, None, (), "Bu insülin türü hızlı etkili öğün alıştırması kapsamı dışında.")

    rows = []
    for _, carbs, _, observation in counts:
        ratio = observation["ratio"] if observation else None
        units = None
        if carbs is None:
            status = "Toplam KH eksik"
        elif ratio is None:
            status = "Öğüne ait İ/K girilmedi"
        elif carbs == 0:
            status = "Planlanan KH sıfır"
        else:
            # Never fall back to the 500-rule estimate or use glucose readings.
            units = carbs / ratio
            status = "Yalnız KH bileşeni"
        rows.append((carbs, ratio, units, status))
    if sum(row[2] for row in rows if row[2] is not None) >= total:
        return Exercise(total, None, (), "Örnek öğünlerin KH bileşeni günlük toplama ulaşıyor "
                        "veya aşıyor. Birimleri ve örnek verilerini kontrol et.")
    return Exercise(total, RULE / total, tuple(rows),
                    "500 kuralı yaklaşık bir eğitim tahminidir. Öğün hesabında yalnız "
                    "o öğün için elle girilen İ/K kullanılır.")
