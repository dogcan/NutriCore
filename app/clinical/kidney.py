"""Fictional adult CKD scenarios. Never infer diagnosis, stage or weight."""
from decimal import Decimal as D

from app.engine.macros import number
from app.engine.protein import GUIDES
from app.engine.targets import Target, compare

PROFILES = {
    "G3a": "G3a · diyaliz yok",
    "G3b": "G3b · diyaliz yok",
    "G4": "G4 · diyaliz yok",
    "G5": "G5 · diyaliz yok",
    "HD": "G5D · idame hemodiyalizi",
    "PD": "G5D · periton diyalizi",
}
WEIGHTS = {"current": "Güncel", "dry": "Kuru", "reference": "Referans", "adjusted": "Düzeltilmiş"}
CHECKS = {
    "stable": "Metabolik stabilite doğrulandı, akut hastalık veya klinik stres yok.",
    "scope": "Gebelik, emzirme, nakil, diyabet, beslenme riski, kırılganlık ve sarkopeni yok.",
    "weight": "Sıvı durumu ve hesap ağırlığının bu örneğe uygunluğu doğrulandı.",
    "matched": "Günlük plan bu bağımsız kurgusal örneğe ait.",
}
# KDOQI 2020 3.1.1 and KDIGO 2024 3.3.2.1. See docs/kidney.md.
ENERGY = (D(25), D(35))
SODIUM_MG = D(2000)


def evaluate(day, scenario):
    stage = scenario.get("stage")
    kind = scenario.get("kind")
    if stage not in PROFILES or kind not in WEIGHTS:
        raise ValueError("Doğrulanmış evre ve hesap ağırlığı türünü seç.")
    age = str(scenario.get("age", ""))
    if not age.isascii() or not age.isdigit() or len(age) > 3 or not 20 <= int(age) <= 120:
        raise ValueError("Kurgusal vaka yaşı 20–120 tam yıl olmalı.")
    kg = number(scenario.get("kg"))
    if not 0 < kg <= 500:
        raise ValueError("Hesap ağırlığı 0 kg üzerinde ve en çok 500 kg olmalı.")
    for field, text in CHECKS.items():
        if scenario.get(field) is not True:
            raise ValueError(f"Kapsam onayı eksik • {text}")

    dialysis = stage in ("HD", "PD")
    _, low, high, _ = GUIDES["5" if dialysis else "4"]
    targets = [Target("protein", "g", kg * D(low), kg * D(high or low))]
    if stage != "PD":
        targets.insert(0, Target("energy", "kcal", kg * ENERGY[0], kg * ENERGY[1]))
    custom = []
    for target in targets:
        raw = scenario.get(target.code, "")
        if raw != "":
            value = number(raw)
            if value <= 0:
                raise ValueError("Bağımsız hedef pozitif olmalı.")
            custom.append(Target(target.code, target.unit, value, value))
    sodium = None
    reason = "Diyalizde bu modül sodyum karşılaştırması yapmaz."
    if not dialysis:
        reason = "Tuz kaybettiren nefropati dışlanmadı. Sodyum karşılaştırması kapalı."
        if scenario.get("sodium_ok") is True:
            nutrient = next((n for n in day.nutrients if n.code == "na"), None)
            if nutrient is None or nutrient.unit != "mg" or nutrient.value.complete_amount is None:
                reason = "Sodyum verisi eksik veya birim mg değil."
            else:
                sodium = nutrient.value.complete_amount
                reason = "Sınırın altında" if sodium < SODIUM_MG else "Sınırda veya üzerinde"
    return compare(day, targets), compare(day, custom) if custom else (), sodium, reason
