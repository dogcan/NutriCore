"""Eğitim için tahminler. Ara basamaklarda yuvarlama yapılmaz."""
from dataclasses import dataclass
from decimal import Decimal as D
from app.engine.composition import calculate


@dataclass(frozen=True)
class Estimate:
    name: str
    kind: str
    kcal: D
    formula: str
    source: str


# Yaş dilimleri: [20,30), [30,60), [60,+). Boy katsayısı metre içindir.
# Her üçlü: kg katsayısı, metre katsayısı, sabit
TABLES = {
    "WHO 1985 (pratik)": ("who85", {
        "male": [(15.3,0,679),(11.6,0,879),(13.5,0,487)],
        "female": [(14.7,0,496),(8.7,0,829),(10.5,0,596)]}),
    "Schofield": ("fao04", {
        "male": [(15.057,0,692.2),(11.472,0,873.1),(11.711,0,587.7)],
        "female": [(14.818,0,486.6),(8.126,0,845.6),(9.082,0,658.5)]}),
    "Henry–Oxford": ("henry05", {
        "male": [(14.4,313,113),(11.4,541,-137),(11.4,541,-256)],
        "female": [(10.4,615,-282),(8.18,502,-11.6),(8.52,421,10.7)]}),
}


def positive(value):
    x = D(str(value))
    if not x.is_finite() or x <= 0:
        raise ValueError("Pozitif ve sonlu sayı gerekli.")
    return x


def compare(case, lbm=None):
    p = case.patient
    w, cm = positive(p.weight_kg), positive(p.height_cm)
    a, sex = p.age, p.gender
    results, notes = [], []
    if a < 20 or case.clinical.fluid != "clear":
        return [], ["20+ ve sıvı etkisi dışlanmış vaka gerekli. Anamnezi kontrol et."]
    if w > 500 or cm < 50 or cm > 280:
        return [], ["Ölçümler eğitim modülü aralığı dışında. kg ve cm birimlerini kontrol et."]
    h = cm / 100

    def add(name, kind, value, formula, source):
        if value > 0:
            results.append(Estimate(name, kind, value, formula, source))
        else:
            notes.append(name + ": pozitif tahmin üretilemedi.")

    if sex in ("male", "female"):
        male = sex == "male"
        if a <= 78:
            k = 5 if male else -161
            add("Mifflin–St Jeor", "REE", 10*w + D("6.25")*cm - 5*a + k,
                f"10×{w} + 6.25×{cm} − 5×{a} {k:+d}", "msj90")
        else:
            notes.append("Mifflin: özgün örneklemin üst yaş sınırı 78.")
        for name,kind,coeff,key in [
            ("Harris–Benedict", "BMR", (13.752,5.003,6.755,66.473) if male else
             (9.563,1.850,4.676,655.096), "hb_table"),
            ("Roza–Shizgal", "REE", (13.397,4.799,5.677,88.362) if male else
             (9.247,3.098,4.330,447.593), "hb84")]:
            x,y,z,b = [D(str(v)) for v in coeff]
            add(name,kind,x*w+y*cm-z*a+b,f"{x}×{w} + {y}×{cm} − {z}×{a} + {b}",key)
        band = 0 if a < 30 else 1 if a < 60 else 2
        for name,(key,table) in TABLES.items():
            x,y,b = [D(str(v)) for v in table[sex][band]]
            formula = f"{x}×{w}" + (f" + {y}×{h}" if y else "") + f" {b:+}"
            add(name,"BMR",x*w+y*h+b,formula,key)
    else:
        notes.append("Referans cinsiyeti eksik. Cinsiyet kullanan denklemler atlandı.")
    if lbm is not None:
        lean = positive(lbm)
        if lean >= w:
            raise ValueError("LBM toplam ağırlıktan küçük olmalı.")
        add("Cunningham 1980","BMR",500+22*lean,f"500 + 22×{lean} LBM","cunn80")
    else:
        notes.append("Cunningham 1980: ayrı LBM girdisi yok.")
    m = case.composition
    ffm = calculate(p,m).get("FFM") if m and m.fluid == "clear" else None
    if ffm is not None:
        add("Katch–McArdle / Cunningham 1991","REE",370+D("21.6")*ffm,
            f"370 + 21.6×{ffm} FFM","cunn91")
    else:
        notes.append("FFM bulunamadı. 6. menüden FM, yağ % veya FFM girilebilir.")
    return results, notes


def pal_total(case, pal):
    # PAL = TEE / BMR. REE, ölçülen enerji veya önceki bir TEE bu fonksiyona giremez.
    factor = positive(pal)
    if not D("1.40") <= factor <= D("2.40"):
        raise ValueError("Bu FAO eğitim profili PAL 1,40–2,40 aralığını destekler.")
    basal = next((r for r in compare(case)[0] if r.name == "Schofield"), None)
    if basal is None:
        raise ValueError("Bu vaka için Schofield BMR hesaplanamadı.")
    return basal.kcal * factor
