"""Shared presentation for desktop and console, with an independent case."""
from app.clinical.kidney import CHECKS, PROFILES, WEIGHTS, SODIUM_MG, evaluate
from app.engine.daily import analyze_day
from app.references import LINKS


def exact(value):
    if value is None:
        return "—"
    return format(value.normalize(), "f").replace(".", ",")


def kidney_result(day, scenario):
    standard, manual, sodium, reason = evaluate(day, scenario)
    stage = scenario["stage"]
    rows = []
    for comparisons, personal in ((standard, False), (manual, True)):
        for row in comparisons:
            n, t = row.nutrient, row.target
            ref = exact(t.low) if t.low == t.high else f"{exact(t.low)}–{exact(t.high)}"
            if personal:
                source = "Elle girilen hedef"
            elif t.code == "energy":
                source = "KDOQI 2020 §3.1.1 · 1C"
            elif stage in ("HD", "PD"):
                source = "KDOQI 2020 §3.0.3 · " + ("1C" if stage == "HD" else "uzman görüşü")
            else:
                source = "KDIGO 2024 §3.3.1.1 · 2C · tek referans, üst sınır değildir"
            rows.append({"name": n.name, "unit": n.unit, "source": source, "reference": ref,
                         "amount": exact(n.value.complete_amount), "status": row.status,
                         "difference": exact(row.difference)})
    if stage == "PD":
        rows.append({"name": "Enerji", "unit": "kcal", "reference": "—", "amount": "—",
                     "difference": "—", "status": "Diyalizat enerjisi kapsam dışında.",
                     "source": "Karşılaştırma kapalı"})
    rows.append({"name": "Sodyum", "unit": "mg", "amount": exact(sodium),
                 "reference": f"< {SODIUM_MG}" if sodium is not None else "—",
                 "difference": "—", "status": reason,
                 "source": "KDIGO 2024 §3.3.2.1 · 2C" if stage not in ("HD", "PD") else "—"})
    return {"profile": f"{PROFILES[stage]} · {scenario['age']} yaş · {WEIGHTS[scenario['kind']]} {scenario['kg']} kg",
            "rows": rows, "sources": [LINKS["kdigo"], LINKS["kdoqi"], LINKS["kdoqi_erratum"]],
            "note": "Planlanan günlük miktarlar. Fark, plan eksi en yakın referans değeridir. "
                    "Potasyum, fosfor ve sıvıya otomatik hedef atanmaz. Tanı veya reçete üretilmez."}


def kidney_menu(ask, plan):
    day = analyze_day(plan)
    print("38 KBH • Aktif vakadan bağımsız kurgusal eğitim örneği")
    for entry in plan:
        print(entry.name, entry.at)
        for line in entry.lines:
            print(line.item.label, line.grams, "g")
    for key, name in PROFILES.items():
        print(key, name)
    stage = ask("Doğrulanmış evre veya diyaliz kodu")
    for key, name in WEIGHTS.items():
        print(key, name)
    scenario = {"stage": stage, "kind": ask("Ağırlık türü kodu"),
                "age": ask("Yaş"), "kg": ask("Hesap ağırlığı (kg)")}
    for field, label in CHECKS.items():
        if ask(label + " e/h", "h").lower() != "e":
            print("Kapsam doğrulanmadı. Hesap yapılmadı.")
            return
        scenario[field] = True
    if stage not in ("HD", "PD"):
        scenario["sodium_ok"] = ask("Tuz kaybettiren nefropati dışlandı mı? e/h", "h").lower() == "e"
    if stage != "PD":
        scenario["energy"] = ask("Ek hedef (kcal/gün, isteğe bağlı)")
    scenario["protein"] = ask("Ek hedef (g protein/gün, isteğe bağlı)")
    result = kidney_result(day, scenario)
    print(result["profile"])
    print("Öge • birim • plan • referans • fark • durum • kaynak")
    for row in result["rows"]:
        print(" • ".join(row[k] for k in ("name", "unit", "amount", "reference", "difference", "status", "source")))
    print(result["note"])
    for url in result["sources"]:
        print(url)
