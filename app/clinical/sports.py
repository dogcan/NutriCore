"""Fictional healthy adult training day, one session, no prescribed intake."""
from datetime import time
from decimal import Decimal as D

from app.engine.macros import number

# Murray & Rosenbloom (2018), Table 3. Per kg body mass per day.
LOADS = {
    "light": ("Hafif · rahat konuşulabilir", 3, 5),
    "moderate": ("Orta · en az 1 saat, konuşulabilir", 5, 7),
    "high": ("Yüksek · en az 1 saat, kısa konuşma", 6, 10),
    "very_high": ("Çok yüksek · en az 1 saat çok yoğun efor", 8, 12),
}
PROTEIN = (D("1.4"), D("2.0"))  # ISSN 2017, position 2
FIELDS = {"kg":"Ölçülen vücut ağırlığı (kg)", "start":"Başlangıç (SS:DD)", "end":"Bitiş (SS:DD)",
          "carbs":"Kişisel kullanılabilir KH hedefi (g/gün, isteğe bağlı)",
          "protein":"Kişisel protein hedefi (g/gün, isteğe bağlı)"}
SCOPE = ("Sağlıklı yetişkin sporcu örneği. Gebelik, emzirme, hastalık, yeme bozukluğu, "
         "enerji kısıtlaması ve düşük enerji kullanılabilirliği şüphesi yok.")
MATCH = "Vücut ağırlığı, tek antrenman ve günün tüm öğünleri bu kurgusal sporcuya ait."
CHECK = "Antrenman yükü ve günlük referansların bu örneğe uygunluğu doğrulandı."


def grams(group, code):
    n = next((n for n in group.nutrients if n.code == code), None)
    if n is None:
        return None
    if n.unit != "g":
        raise ValueError(f"{code} birimi gram olmalı.")
    return n.value.complete_amount


def values(group):
    amino = [grams(group, k) for k in ("leu", "ile", "val")]
    return (grams(group, "carb_total"), grams(group, "carb_available"), grams(group, "protein"),
            amino[0], None if None in amino else sum(amino))


def minute(raw):
    try:
        value = time.fromisoformat(raw)
    except (ValueError, TypeError):
        raise ValueError("Saati 08:30 biçiminde gir.") from None
    if value.tzinfo or value.isoformat(timespec="minutes") != raw:
        raise ValueError("Saati 08:30 biçiminde gir.")
    return value.hour * 60 + value.minute


def compare(actual, limits, weight, personal):
    low, high = (weight * x for x in limits)
    goal = None if personal == "" else number(personal)
    if goal == 0:
        raise ValueError("Kişisel hedef pozitif olmalı.")
    state = "Veri eksik"
    if actual is not None:
        state = "Altında" if actual < low else "Üzerinde" if actual > high else "Aralıkta"
    return (actual, None if actual is None else actual / weight, low, high, state, goal,
            None if goal is None or actual is None else actual - goal)


def evaluate(entries, day, data):
    key = data.get("profile")
    if not isinstance(key, str) or key not in LOADS:
        raise ValueError("Antrenman yükü seç.")
    if any(data.get(k) is not True for k in ("matched", "eligible", "scope")):
        raise ValueError("Kapsam ve plan doğrulanmalı.")
    age = str(data.get("age"))
    if not age.isascii() or not age.isdigit() or len(age) > 3 or not 20 <= int(age) <= 120:
        raise ValueError("Yaş 20–120 tam yıl olmalı.")
    weight = number(data.get("kg"))
    if not 0 < weight <= 1000:
        raise ValueError("Geçerli pozitif ağırlık gir.")
    start, end = minute(data.get("start")), minute(data.get("end"))
    if end <= start or (key != "light" and end - start < 60):
        raise ValueError("Tek gün içinde başlangıç ve bitişi, yükün süre koşulunu kontrol et.")
    meals = []
    for entry, meal in zip(entries, day.meals, strict=True):
        phase = "Saat yok"
        if entry.at:
            at = minute(entry.at)
            if at < start:
                phase = f"{start-at} dk önce"
            elif at >= end:
                phase = f"{at-end} dk sonra"
            else:
                phase = "Antrenmanda"
        meals.append((entry.name, entry.at or "—", phase, *values(meal)))
    totals = values(day)
    return {"carbs":compare(totals[1], LOADS[key][1:], weight, data.get("carbs","")),
            "protein":compare(totals[2], PROTEIN, weight, data.get("protein","")),
            "meals":meals, "totals":totals, "minutes":end-start}
