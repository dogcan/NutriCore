"""Render one diabetes report for both user interfaces."""
from decimal import Decimal

from app.clinical.diabetes import PROFILES, FIBER_PER_1000, evaluate
from app.clinical.carb_counting import count, GRAMS_PER_EXCHANGE
from app.engine.daily import analyze_day
from app.clinical import insulin_exercise as insulin
from app.references import LINKS

SCOPE = "Tip doğrulandı. Kurgusal yetişkin örneğinde gebelik, emzirme veya akut hastalık yok."
MATCHED = "Bu günlük plan bağımsız eğitim örneğine ait."


def display(value):
    return "—" if value is None else format(value.normalize(), "f").replace(".", ",")


FIELDS = {
    "estimate": "KH tahmini (g)",
    "ratio": "İ/K · 1 ünite için KH (g)",
    "sensitivity": "İDF (mg/dL/ünite)",
    "before": "Öğün öncesi glukoz (mg/dL)",
    "after": "Öğün sonrası glukoz (mg/dL)",
    "minutes": "Öğün başlangıcından sonra (dk)",
}


def servings(value):
    if value is None:
        return "—"
    if 0 < value < 0.01:
        return "<0,01"
    return f"{value:.2f}".replace(".", ",")


def exercise_report(settings, items, entries):
    result = insulin.calculate(settings, items)
    summary = (f"{insulin.METHODS[settings['method']]} · {insulin.TYPES[settings['kind']]} · "
               f"Beyan edilen toplam {display(result.total)} ünite/24 saat")
    estimate = ""
    if result.estimate is not None:
        estimate = ("500 kuralı • 1 ünite için yaklaşık "
                    f"{display(result.estimate.quantize(Decimal('0.001')))} g KH")
    rows = []
    for i, (carbs, ratio, units, status) in enumerate(result.rows):
        theory = "—"
        if units is not None:
            theory = "<0,001" if units < Decimal("0.001") else f"{units:.3f}".replace(".", ",")
        rows.append([f"{i+1}. {entries[i].at} {entries[i].name}", display(carbs), display(ratio),
                     theory, status])
    return {"summary": summary, "estimate": estimate, "notice": result.notice, "warning": insulin.WARNING,
            "headers": ["Öğün", "KH (g)", "Girilen İ/K (g/ünite)", "Teorik KH bileşeni (ünite)", "Kapsam"],
            "rows": rows, "sources": [LINKS["ucsf_insulin_math"], LINKS["ada_easd_adults_2026"]]}


def counting_report(entries, day, records, settings=None):
    items, daily = count(entries, day, records)
    foods, estimates, readings = [], [], []
    for i, (lines, amount, units, observation) in enumerate(items, 1):
        name = f"{i}. {entries[i-1].name}"
        for label, grams, value, portion in lines:
            carbs = display(value.amount) if value else "—"
            if value and value.gaps and value.amount is not None:
                carbs = "≥" + carbs
            foods.append([name, label, display(grams), carbs, servings(portion)])
        foods.append([name, "Öğün toplamı", "", display(amount), servings(units)])
        if observation is not None:
            estimates.append([name, display(observation["estimate"]), display(amount),
                              display(observation["error"]), display(observation["ratio"]),
                              display(observation["sensitivity"])])
            readings.append([name] + [display(observation[k]) for k in ("before", "after", "minutes", "delta")])
    tables = [{"title": "Karbonhidrat sayımı",
               "headers": ["Öğün", "Besin veya tarif", "Net g", "KH (g)", "KH değişimi"], "rows": foods}]
    if records is not None:
        tables.extend([
            {"title": "İleri sayım • Fark = plan − tahmin",
             "headers": ["Öğün", "Tahmin (g)", "Plan (g)", "Fark (g)", "İ/K (g/ünite)", "İDF (mg/dL/ünite)"],
             "rows": estimates},
            {"title": "Kurgusal glukoz takibi • mg/dL",
             "headers": ["Öğün", "Önce", "Sonra", "Başlangıçtan sonra (dk)", "Sonra − önce"],
             "rows": readings},
        ])
    exercise = exercise_report(settings, items, entries) if settings is not None else None
    return {"exercise": exercise, "tables": tables, "daily": f"Günlük KH değişimi • {servings(daily)}",
            "explanation": f"1 KH değişimi ≈ {GRAMS_PER_EXCHANGE} g toplam KH. "
                           "≥ bilinen katkıdır. Eksik veride değişim sayısı gösterilmez. "
                           "İ/K ve İDF yalnız kullanıcı beyanıdır. Ölçümler oturumda kalır.",
            "sources": [LINKS[k] for k in ("cdc_carb_count", "ada_food_label", "ucsf_ratio", "cdc_glucose_log")]}


def diabetes_result(entries, day, scenario):
    meals, totals, fiber, minimum, meets = evaluate(day, scenario)
    t1 = scenario["profile"] == "T1"
    headers = ["Öğün", "Toplam KH (g)"]
    headers += ["KH hedefi (g)", "Fark (g)", "Protein (g)", "Yağ (g)"] if t1 else ["Günlük KH payı (%)"]
    rows = []
    for i, (entry, data) in enumerate(zip(entries, meals, strict=True), 1):
        row = [f"{i}. {entry.at} {entry.name}", display(data["carbs"])]
        if t1:
            row.extend(display(data[key]) for key in ("goal", "difference", "protein", "fat"))
        else:
            share = data["share"]
            row.append("—" if share is None else f"{share:.2f}".replace(".", ","))
        rows.append(row)
    status = "Karşılaştırma için tam lif ve pozitif, tam enerji verisi gerekli."
    if meets is not None:
        status = "Referansa eşit veya üzerinde." if meets else "Referansın altında."
    return {"title": f"{PROFILES[scenario['profile']]} · {scenario['age']} yaş",
            "counting": counting_report(entries, day, scenario.get("observations"), scenario.get("insulin")),
            "headers": headers, "rows": rows,
            "totals": [[label, display(value), display(goal), display(delta)]
                       for label, value, goal, delta in totals],
            "fiber": f"Lif (g/gün) • Plan {display(fiber)} • Referans ≥ {display(minimum)} • {status}",
            "source": f"ADA 2027 · Tablo 5.2 · 5.24 (B) · ≥ {FIBER_PER_1000} g lif/1000 kcal",
            "url": LINKS["ada27_nutrition"],
            "note": "KH toplam karbonhidrattır. Hedefler elle girilir. Fark = plan − hedef. "
                    "— Eksik veri veya girilmemiş hedef. Uygulama dozu önerilmez ve glisemik yanıt tahmin edilmez."}


def diabetes_menu(ask, plan):
    day = analyze_day(plan)
    print("39 Diyabet • Aktif vakadan bağımsız kurgusal eğitim örneği")
    for i, entry in enumerate(plan, 1):
        print(i, entry.at, entry.name)
        for line in entry.lines:
            print(line.item.label, line.grams, "g")
    profile = ask("Temel KH sayımı • 1 Tip 1   2 Tip 2 | İleri sayım • 1+ Tip 1   2+ Tip 2 | İnsülin alıştırması • 1i Tip 1   2i Tip 2")
    exercise = profile in ("1i", "2i")
    advanced = exercise or profile in ("1+", "2+")
    if advanced:
        profile = profile[0]
    if profile not in ("1", "2"):
        raise ValueError("1 veya 2 seç.")
    scenario = {"profile": "T" + profile, "age": ask("Yaş")}
    for key, label in (("scope", SCOPE), ("matched", MATCHED)):
        if ask(label + " e/h", "h").lower() != "e":
            print("Kapsam doğrulanmadı. Hesap yapılmadı.")
            return
        scenario[key] = True
    print("Hedefler isteğe bağlıdır. Boş bırakmak için Enter.")
    if profile == "1":
        scenario["goals"] = [ask(f"{i}. {e.name} toplam KH hedefi (g)") for i, e in enumerate(plan, 1)]
    else:
        scenario["carbs"] = ask("Günlük toplam KH hedefi (g)")
        scenario["energy"] = ask("Günlük enerji hedefi (kcal)")
    if exercise:
        print(insulin.WARNING)
        for key, label in insulin.METHODS.items():
            print(key, label)
        method = ask("Yöntem kodu")
        for key, label in insulin.TYPES.items():
            print(key, label)
        scenario["insulin"] = {"method": method, "kind": ask("İnsülin türü kodu"),
                               "total": ask("24 saatlik toplam insülin (bazal ve tüm boluslar dahil, ünite)")}
    if advanced:
        print("Yalnız kurgusal ölçümler. Her öğünde doğrulanmış İ/K yoksa alanı boş bırak.")
        scenario["observations"] = []
        for i, entry in enumerate(plan, 1):
            print(i, entry.name, entry.at)
            scenario["observations"].append({k: ask(label) for k, label in FIELDS.items()})
    if exercise:
        if ask(insulin.CONFIRM + " e/h", "h").lower() != "e":
            print("İnsülin alıştırması iptal edildi.")
            return
        scenario["insulin"]["confirmed"] = True
    result = diabetes_result(plan, day, scenario)
    print(result["title"])
    print(" | ".join(result["headers"]))
    for row in result["rows"]:
        print(" | ".join(row))
    counting = result["counting"]
    print(counting["explanation"])
    for table in counting["tables"]:
        print(table["title"])
        print(" | ".join(table["headers"]))
        for row in table["rows"]:
            print(" | ".join(row))
    print(counting["daily"])
    if exercise:
        report = counting["exercise"]
        for key in ("warning", "summary", "estimate", "notice"):
            if report[key]:
                print(report[key])
        if report["rows"]:
            print(" | ".join(report["headers"]))
            for row in report["rows"]:
                print(" | ".join(row))
        for url in report["sources"]:
            print(url)
    print("Gün toplamı | Plan | Hedef | Fark")
    for row in result["totals"]:
        print(" | ".join(row))
    for key in ("fiber", "source", "url", "note"):
        print(result[key])
    for url in counting["sources"]:
        print(url)
