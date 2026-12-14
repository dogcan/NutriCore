"""Genel yetişkin eğitim senaryoları. Girdi her zaman aktif vakadır."""
import re
from decimal import Decimal as D
from dataclasses import dataclass
from app.clinical.energy_choice import choose
from app.engine.energy import compare, pal_total


@dataclass(frozen=True)
class Estimate:
    label: str
    base: D
    factor: D
    total: D
    source: str
    warnings: tuple[str, ...]


def estimate(case, context, mode, manual=None, *, equation="msj90"):
    if context.setting != "general" or context.measured_ree is not None:
        raise ValueError("Bu ekran yalnızca ölçümsüz genel yetişkin profili içindir. Menü 13'e dön.")
    decision = choose(case, context)
    if decision.kind != "REE" or decision.kcal is None:
        raise ValueError(" ".join((decision.method, decision.reason, *decision.checks)))
    if equation not in ("msj90", "hb84") or (mode == "3" and equation != "msj90"):
        raise ValueError("Bu yöntem için denklem seçimi geçersiz.")
    presets = {"1": ("Sedanter", D("1.2")), "2": ("Hafif aktif", D("1.4"))}
    if mode in presets:
        if manual is not None:
            raise ValueError("İkinci katsayı uygulanamaz.")
        name, factor = presets[mode]
        if equation == "hb84":
            row = next((r for r in compare(case)[0] if r.source == equation), None)
            if row is None:
                raise ValueError("Harris–Benedict için uygun veri bulunamadı.")
            return Estimate(f"{name} • {row.name} REE", row.kcal, factor,
                            row.kcal * factor, equation, decision.checks)
        return Estimate(f"{name} • {decision.method} REE", decision.kcal, factor,
                        decision.kcal * factor, "msj90", decision.checks)
    if mode != "3":
        raise ValueError("Geçersiz yöntem.")
    raw = str(manual).strip().replace(",", ".")
    if not re.fullmatch(r"[12](?:\.[0-9]{1,2})?", raw):
        raise ValueError("PAL için en fazla iki ondalık basamak kullan.")
    factor = D(raw)
    total = pal_total(case, factor)
    base = next(row.kcal for row in compare(case)[0] if row.name == "Schofield")
    group = "Sedanter veya hafif" if factor < D("1.70") else (
        "Aktif veya orta" if factor < 2 else "Çok aktif")
    return Estimate(f"{group} • Schofield BMR", base, factor, total, "fao04",
                    ("Bireysel enerji harcaması tahminden farklı olabilir.",))
