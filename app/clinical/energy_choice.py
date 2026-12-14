"""Kurgusal olguda yöntem seçimi. Hiçbir dal beslenme reçetesi üretmez."""
from dataclasses import dataclass
from decimal import Decimal as D
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from app.engine.energy import compare
from app.engine.weight_history import months_before
from app.models.case import Case

Answer = Literal["yes", "no", "unknown"]


class Context(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    setting: Literal["general", "sport", "ward", "icu", "special"]
    nutrition_risk: Answer = "unknown"
    polymorbid: Answer = "unknown"
    ventilated: Answer = "unknown"
    measured_ree: D | None = Field(default=None, gt=0, max_digits=9, decimal_places=3)


@dataclass(frozen=True)
class Decision:
    method: str
    reason: str
    checks: tuple[str, ...]
    sources: tuple[str, ...]
    kind: str = ""
    kcal: D | None = None
    formula: str = ""


def loss_signal(c):
    h = c.history()
    for interval in h.previous:
        old = interval.previous
        if old.fluid != "clear" or h.current.fluid != "clear" or interval.intent != "unplanned":
            continue
        percent = 5 if old.day >= months_before(h.current.day, 6) else 10
        if (old.kg - h.current.kg) * 100 > old.kg * percent:
            return True
    return False


def choose(c: Case, ctx: Context) -> Decision:
    p = c.patient
    kg = D(str(p.weight_kg))
    bmi = kg / (D(str(p.height_cm)) / 100) ** 2
    checks, refs = [], []

    def result(method, reason, kind="", kcal=None, formula=""):
        return Decision(method, reason, tuple(checks), tuple(dict.fromkeys(refs)), kind, kcal, formula)

    if ctx.setting == "general":
        refs.append("msj90")
    if ctx.setting == "icu":
        refs.append("espen_icu_2023")
        if ctx.ventilated == "unknown":
            checks.append("Mekanik ventilasyon durumunu doğrula.")
        checks.append("Yoğun bakım evresi ve ölçüm koşulları ekipçe değerlendirilmeli.")
    elif ctx.setting == "ward":
        refs.append("pmi24")
        if ctx.polymorbid == "unknown":
            checks.append("Birden fazla hastalığı bulunan dahiliye hastası kapsamını doğrula.")
    elif ctx.setting == "sport":
        refs.append("athletes23")
        checks.append("Branş, antrenman yükü ve ölçüm koşullarını incele.")
    if p.age >= 65:
        refs.append("geri22")
        checks.append("İleri yaşta işlevsellik, aktivite, tolerans ve hastalık yükünü incele.")
    if c.clinical.fluid != "clear":
        checks.append("Sıvı etkisi dışlanmadı. Ölçüm ve kuru ağırlığı değerlendir.")
    if ctx.nutrition_risk != "no":
        checks.append("Beslenme risk değerlendirmesini tamamla veya pozitif taramayı incele.")
    loss = loss_signal(c)
    if loss:
        refs.append("glim_2025")
        checks.append("İstemsiz kayıp eşiği aşılmış. Tek başına malnütrisyon tanısı koydurmaz.")
    if c.clinical.diagnoses:
        checks.append("Tanı notu mevcut. Serbest metin otomatik yorumlanmaz.")
    if bmi < D("18.5"):
        refs.append("cdc_bmi")
        checks.append("Düşük BKİ ve beslenme öyküsü birlikte değerlendirilmeli.")
    if loss and ctx.nutrition_risk == "no":
        checks.append("Tarama yanıtı ile kilo öyküsünü birlikte yeniden kontrol et.")
    if ctx.setting == "special":
        return result("Özel protokol", "Gebelik, emzirme veya diğer özel durumlar bu hesaplama kapsamının dışında.")
    if ctx.measured_ree is not None:
        checks.append("Kullanıcı girdisi. Ölçüm kalitesi yazılım tarafından doğrulanmadı.")
        return result("İndirekt kalorimetri", "Bildirilen ölçüm ayrı gösterilir. Hedef veya TEE değildir.",
                      "Ölçülen REE", ctx.measured_ree)
    if ctx.setting == "icu":
        if ctx.ventilated == "yes":
            return result("İndirekt kalorimetri", "Mekanik ventilasyonda ESPEN 2023 öneri 19. Otomatik formül yok.")
        return result("Yoğun bakım değerlendirmesi", "Rutin erişkin denklemi seçilmedi.")
    if c.clinical.fluid != "clear" or ctx.nutrition_risk != "no" or loss or bmi < D("18.5"):
        return result("Ön değerlendirme", "Otomatik tahmin için gerekli koşullar doğrulanmadı.")
    if kg > 500 or not 50 <= p.height_cm <= 280:
        return result("Birim kontrolü", "Eğitim aralığı dışında. kg ve cm değerlerini kontrol et.")
    if ctx.setting == "ward":
        if ctx.polymorbid == "yes" and p.age >= 65 and bmi < 30:
            return result("ESPEN 2024 • öneri 6", "Ölçüm yok, 65+ çoklu hastalıklı dahiliye eğitim vakası. Yaklaşık TEE.",
                          "TEE",kg*27,f"27 × {kg} kg (mevcut ağırlık)")
        return result("Servis protokolünü kontrol et", "27 kcal/kg genel servis katsayısı değildir. Bu profil otomatik uygulanmadı.")
    if c.clinical.diagnoses:
        return result("Tanı notunu incele", "Genel veya sporcu profilinin uygunluğu belirsiz.")
    if ctx.setting == "general" and p.age >= 65:
        return result("Geriatrik değerlendirme", "Bireysel gereksinimler değerlendirilmeden tek bir katsayı seçilmedi.")
    if ctx.setting == "sport":
        key = "cunn91"
        refs.append(key)
        if not c.composition or c.composition.method not in ("BIA","DXA"):
            checks.append("6. menüde uygun BIA/DXA oturumu ve yağsız kütle verisi gerekli.")
            return result("FFM verisini kontrol et", "Toplam ağırlık veya iskelet kası FFM yerine kullanılmaz.")
    else:
        key = "msj90"
        refs.append(key)
        if bmi >= 25:
            refs.append("obesity16")
            checks.append("BKİ ≥25. Bireysel hata olabilir. PAL veya zayıflama hedefi eklenmedi.")
        if p.gender not in ("female","male"):
            checks.append("3. menüde denklemin gerektirdiği cinsiyet katsayısı için referansı kontrol et.")
    rows, notes = compare(c)
    row = next((x for x in rows if x.source == key), None)
    if row is None:
        checks.extend(n for n in notes if not n.startswith("Cunningham 1980"))
        return result("Eksik veya kapsam dışı girdi", "Uygun denklem sonucu bulunamadı.")
    why = ("FFM mevcut. Sporcu için karşılaştırma adayı, branşa özgü doğrulama yok."
           if key == "cunn91" else "Genel yetişkin eğitim profili. Ölçüm yok, yaş, boy ve güncel ağırlık kullanıldı.")
    return result(row.name, why, row.kind, row.kcal, row.formula)
