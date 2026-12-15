"""Single-nutrient matching and group exchanges for a daily plan line."""
from decimal import Decimal as D, ROUND_HALF_UP

from app.engine.meal import Line

# KSÜ DIY.PL.001, rev. 0. SR Legacy matches are NutriCore examples.
# FDC ID -> (group, grams per exchange)
PORTIONS = {
    "174924": ("Ekmek", 25), "172684": ("Ekmek", 25),
    "170440": ("Ekmek", 100), "169999": ("Ekmek", 150),
    "171534": ("Et", 30), "174031": ("Et", 30),
    "172217": ("Süt", 200), "171284": ("Süt", 200),
    "171413": ("Yağ", 5), "173430": ("Yağ", 5),
    "170187": ("Yağ", 10), "170581": ("Yağ", 10),
    "169261": ("Sebze", 100), "169141": ("Sebze", 150),
    "168463": ("Sebze", 150), "169229": ("Sebze", 150),
    "171688": ("Meyve", 100), "169118": ("Meyve", 120),
    "167762": ("Meyve", 200), "173944": ("Meyve", 75),
    "167765": ("Meyve", 200), "168153": ("Meyve", 100),
    "167755": ("Meyve", 130), "169910": ("Meyve", 90),
}


def alternatives(item):
    if item.fdc not in PORTIONS:
        raise ValueError("Bu satır klasik listede yok. Öge eşleştirmeyi kullanabilirsin.")
    group, _ = PORTIONS[item.fdc]
    return [key for key, (name, _) in PORTIONS.items()
            if name == group and key != item.fdc]


def positive(item):
    return {n.code: n for n in item.nutrients if n.value.complete_amount}


def propose(line, target, code=None):
    """None selects the group method. Recompute totals from the rounded mass."""
    source = line.item
    if source == target or (source.fdc and source.fdc == target.fdc):
        raise ValueError("Farklı bir besin seç.")
    if code is None:
        if target.fdc not in alternatives(source):
            raise ValueError("Aynı değişim grubundan seçim yap.")
        grams = line.grams * PORTIONS[target.fdc][1] / PORTIONS[source.fdc][1]
    else:
        old = positive(source).get(code)
        new = positive(target).get(code)
        if not old or not new or old.unit != new.unit or old.name != new.name:
            raise ValueError("İki satırda da aynı öge için tam ve pozitif değer gerekli.")
        grams = line.scaled(old.value).amount * target.basis_g / new.value.amount
    return Line(target, grams.quantize(D("0.01"), rounding=ROUND_HALF_UP))
