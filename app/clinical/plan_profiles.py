"""Adult teaching profiles. No diagnoses, inferred histories or automatic diet changes."""
from decimal import Decimal as D

from app.engine.macros import FACTORS, number

SCOPE = ("Kurgusal yetişkinin profili doğrulandı. Gebelik, emzirme, akut hastalık, "
         "beslenme riski veya farklı hedef gerektiren ek durum yok.")
MATCH = "Tüm günü ve bu örneğe ait öğünleri kontrol ettim."

# Numeric fields are user statements, never inferred from food names.
PROFILES = {
    "ht": ("Hipertansiyon", "Tuz kaybı veya özel sodyum gereksinimi yok.",
           {"salt": "Plana dahil olmayan ek tuz (g, yoksa 0)",
            "limit": "Kişisel sodyum sınırı (mg, isteğe bağlı)"}, ["who_sodium"]),
    "heart": ("Kardiyovasküler hastalıklar", "Doymuş yağ karşılaştırması bu örnek için uygun.",
              {"limit": "Kişisel doymuş yağ sınırı (enerji %, isteğe bağlı)"}, ["aha_sfa", "fat_energy"]),
    "liver": ("Karaciğer · MASLD", "MASLD doğrulandı. Siroz ve alkol ilişkili karaciğer hastalığı yok.",
              {"drinks": "Şeker ile tatlandırılmış içecekler (mL, yoksa 0)",
               "limit": "Kişisel enerji hedefi (kcal, isteğe bağlı)"}, ["masld_2024"]),
    "gut": ("Gastrointestinal · İrritabl bağırsak sendromu", "İBS doğrulandı. Özel eliminasyon diyeti uygulanmıyor.",
            {"cups": "Çay ve kahve toplamı (fincan, yoksa 0)",
             "limit": "Kişisel lif hedefi (g, isteğe bağlı)"}, ["nice_ibs"]),
    "obesity": ("Obezite · Enerji dengesi", "Ağırlık yönetimi planı uzman gözetiminde. Yeme bozukluğu yok.",
                {"tee": "Doğrulanmış enerji harcaması (kcal/gün)",
                 "limit": "Kişisel enerji hedefi (kcal, isteğe bağlı)"}, ["nice_energy"]),
    "metabolic": ("Metabolik sendrom", "Metabolik sendrom doğrulandı. Özel sodyum gereksinimi yok.",
                  {"salt": "Plana dahil olmayan ek tuz (g, yoksa 0)",
                   "limit": "Kişisel enerji hedefi (kcal, isteğe bağlı)"},
                  ["nhlbi_metabolic", "who_sodium", "aha_sfa", "fat_energy"]),
}
UNITS = {"na":"mg", "sfa":"g", "energy":"kcal", "fiber":"g", "protein":"g", "fat":"g"}
FOCUS = {"ht":"na", "heart":"sfa", "liver":"energy", "gut":"fiber",
         "obesity":"energy", "metabolic":"na"}


def amount(group, code):
    n = next((n for n in group.nutrients if n.code == code), None)
    if n is None:
        return None
    if n.unit != UNITS[code]:
        raise ValueError(f"Beklenen birim {UNITS[code]} • {code}")
    return n.value.complete_amount


def inputs(data, definitions):
    key = data.get("profile")
    if not isinstance(key, str) or key not in definitions:
        raise ValueError("Bir profil seç.")
    age = str(data.get("age", ""))
    if not age.isascii() or not age.isdigit() or len(age) > 3 or not 20 <= int(age) <= 120:
        raise ValueError("Yaş 20–120 tam yıl olmalı.")
    if any(data.get(flag) is not True for flag in ("scope", "eligible", "matched")):
        raise ValueError("Kapsamı, profil koşullarını ve planı doğrula.")
    fields = {}
    for name, label in definitions[key][2].items():
        raw = data.get(name, "")
        if name == "limit" and raw == "":
            continue
        try:
            fields[name] = number(raw)
        except ValueError:
            raise ValueError(f"{label} • En çok iki ondalıklı sayı gir.") from None
        if name in ("limit", "tee") and fields[name] == 0:
            raise ValueError(f"{label} pozitif olmalı.")
    return key, fields


def below(value, limit):
    if value is None:
        return "Eksik veri"
    return "Sınırın altında" if value < limit else "Sınırda veya üzerinde"


def evaluate(day, data):
    key, fields = inputs(data, PROFILES)
    limit = fields.get("limit")
    rows, notes = [], []
    energy = amount(day, "energy")

    def compare(label, value, reference, status=None):
        if value is None:
            status = "Eksik veri"
        elif status is None:
            status = "Eşit" if value == reference else "Altında" if value < reference else "Üzerinde"
        rows.append((label, value, reference, status))

    if key in ("ht", "metabolic"):
        sodium = amount(day, "na")
        extra = fields["salt"] * 400
        total = None if sodium is None else sodium + extra
        rows.append(("Ek tuzdan sodyum (mg)", extra, None, "Beyandan hesaplandı"))
        compare("Toplam sodyum (mg)", total, "< 2000", below(total, 2000))
        rows.append(("Tuz eşdeğeri (g)", total / 400 if total is not None else None, None,
                     "Yaklaşık" if total is not None else "Eksik veri"))
        if key == "ht" and limit is not None:
            compare("Kişisel sodyum (mg)", total, f"< {limit}", below(total, limit))
        notes.append("WHO yetişkin referansı. Ek tuz yalnız bu karşılaştırmada yer alır. Potasyum hedefi atanmaz.")

    if key in ("heart", "metabolic"):
        fat = amount(day, "sfa")
        share = fat * FACTORS[2] * 100 / energy if energy and fat is not None else None
        if share is not None and share > 100:
            raise ValueError("Doymuş yağ enerjisi toplam enerjiyi aşıyor. Kayıtları denetle.")
        compare("Doymuş yağın enerji payı (%)", share, "< 6", below(share, 6))
        if key == "heart" and limit is not None:
            if limit > 100:
                raise ValueError("Yüzde 100’ü aşamaz.")
            compare("Kişisel doymuş yağ (%)", share, f"< {limit}", below(share, limit))
        notes.append("AHA referansı. Pozitif enerji ve tam doymuş yağ verisi gerekir. Genişletilmiş katalog için Menü 26.")

    if key == "liver":
        drinks = fields["drinks"]
        compare("Şekerli içecek beyanı (mL)", drinks, "Kaçınma", "Planda var" if drinks else "0 mL beyan edildi")
        notes.append("EASL 2024 • Şekerli içecekler toplam şeker verisinden çıkarılamaz. İçeceği plana ayrıca dahil et.")
        notes.append("Akdeniz tipi beslenme ve yoğun işlenmiş ürünleri ayrıca değerlendir. Fibrozis veya karaciğer yağı tahmin edilmez.")

    if key == "gut":
        cups = fields["cups"]
        compare("Çay ve kahve (fincan)", cups, "≤ 3", "Sınır içinde" if cups <= 3 else "Sınırın üzerinde")
        fiber = amount(day, "fiber")
        if limit is None:
            rows.append(("Toplam lif (g)", fiber, None, "Plan" if fiber is not None else "Eksik veri"))
        else:
            compare("Kişisel lif (g)", fiber, limit)
        notes.append("Öğün düzeni ve belirtiler birlikte incelenmeli. Toplam lif, çözünür lif veya FODMAP miktarını göstermez.")

    if key == "obesity":
        tee = fields["tee"]
        if energy is None or energy <= 1200 or (limit is not None and limit <= 1200):
            notes.append("Enerji eksik veya plan ya da hedef ≤ 1200 kcal. Bu örnekte denge hesabı kapalı. Uzman değerlendirmesi gerekir.")
            limit = None
        else:
            compare("Plan / harcama (kcal)", energy, tee)
            rows.append(("Enerji farkı (kcal)", energy - tee, None, "Plan − harcama"))
        notes.append("NICE NG246 • Enerji farkı tek başına yeterlilik göstermez. Kilo kaybı tahmini yapılmaz.")
    if key in ("obesity", "liver", "metabolic"):
        if limit is not None:
            compare("Kişisel enerji (kcal)", energy, limit)
        elif key != "obesity":
            rows.append(("Enerji (kcal)", energy, None, "Plan" if energy is not None else "Eksik veri"))
    if key == "metabolic":
        notes.append("NHLBI • Eklenmiş şeker, alkol ve besin kalitesini ayrıca değerlendir. Sendrom tanısı veya DASH puanı üretilmez.")
    return rows, notes
