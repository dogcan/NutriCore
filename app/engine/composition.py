"""Aynı ölçüm oturumuna ait veriler. İndeksler kg/m², kavrama kg."""
from decimal import Decimal as D
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Composition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    method: Literal["DXA", "BIA", "other"] = "other"
    device: str | None = None
    fat_pct: D | None = Field(None, gt=0, lt=100)
    fm_kg: D | None = Field(None, gt=0)
    ffm_kg: D | None = Field(None, gt=0)
    smm_kg: D | None = Field(None, gt=0)
    asm_kg: D | None = Field(None, gt=0)
    water_l: D | None = Field(None, gt=0)
    phase_deg: D | None = Field(None, gt=0, lt=90)
    frequency_khz: D | None = Field(None, gt=0)
    grip_kg: D | None = Field(None, ge=0)
    fluid: Literal["clear", "affected", "unknown"] = "unknown"
    compare: bool = False

    @model_validator(mode="after")
    def check_inputs(self):
        if sum(x is not None for x in (self.fm_kg, self.ffm_kg, self.fat_pct)) > 1:
            raise ValueError("Yağ yüzdesi, FM veya FFM alanlarından yalnızca birini gir.")
        if self.phase_deg is not None and self.frequency_khz is None:
            raise ValueError("Faz açısı için ölçüm frekansı gerekli.")
        if self.method != "BIA" and any(x is not None for x in
                (self.water_l, self.phase_deg, self.frequency_khz)):
            raise ValueError("Bu sürümde su ve faz verileri BIA oturumuna aittir.")
        return self


def calculate(patient, m: Composition):
    kg, cm = D(str(patient.weight_kg)), D(str(patient.height_cm))
    if not all(x.is_finite() and x > 0 for x in (kg, cm)):
        raise ValueError("Boy veya ağırlık geçersiz.")
    h2 = (cm / 100) ** 2
    fm = m.fm_kg
    if m.fat_pct is not None:
        fm = kg * m.fat_pct / 100
    elif m.ffm_kg is not None:
        fm = kg - m.ffm_kg
    if fm is not None and not 0 < fm < kg:
        raise ValueError("FM ve FFM toplam ağırlıktan küçük olmalı.")
    ffm = kg - fm if fm is not None else None
    if m.water_l is not None and m.water_l >= kg:
        raise ValueError("Su hacmi ve ağırlık birimlerini kontrol et.")
    for value in (m.smm_kg, m.asm_kg):
        if value is not None and (value >= kg or (ffm is not None and value > ffm)):
            raise ValueError("Kas ölçümü ağırlıkla tutarsız.")
    if m.smm_kg is not None and m.asm_kg is not None and m.asm_kg > m.smm_kg:
        raise ValueError("ASM, toplam SMM'yi aşamaz. Ölçüm tanımlarını kontrol et.")
    result = {}
    if fm is not None:
        result.update(FM=fm, FFM=ffm, BFP=100*fm/kg, FMI=fm/h2, FFMI=ffm/h2)
    if m.asm_kg is not None:
        result.update(ASM=m.asm_kg, ASMI=m.asm_kg/h2)
    for key, value in (("SMM", m.smm_kg), ("TBW", m.water_l), ("PhA", m.phase_deg),
                       ("Frekans", m.frequency_khz), ("Kavrama", m.grip_kg)):
        if value is not None:
            result[key] = value
    if not result or set(result) == {"Frekans"}:
        raise ValueError("En az bir ölçüm gir.")
    return result


def compare_ewgsop(patient, m):
    """Yalnızca eğitim karşılaştırması. 65+ ve DXA seçimi proje kapsamıdır."""
    calculate(patient, m)
    if not m.compare or patient.age < 65 or patient.gender not in ("male", "female"):
        return {}
    grip, index = (27, D("7")) if patient.gender == "male" else (16, D("5.5"))
    flags = {}
    if m.grip_kg is not None:
        flags["Kavrama"] = m.grip_kg < grip
    if m.asm_kg is not None and m.method == "DXA" and m.fluid == "clear":
        flags["ASMI"] = m.asm_kg < index * (D(str(patient.height_cm))/100)**2
    return flags
