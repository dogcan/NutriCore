"""Render one diabetes report for both user interfaces."""
from app.clinical.diabetes import PROFILES, FIBER_PER_1000, evaluate
from app.engine.daily import analyze_day
from app.references import LINKS

SCOPE = "Tip doğrulandı. Kurgusal yetişkin örneğinde gebelik, emzirme veya akut hastalık yok."
MATCHED = "Bu günlük plan bağımsız eğitim örneğine ait."


def display(value):
    return "—" if value is None else format(value.normalize(), "f").replace(".", ",")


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
            "headers": headers, "rows": rows,
            "totals": [[label, display(value), display(goal), display(delta)]
                       for label, value, goal, delta in totals],
            "fiber": f"Lif (g/gün) • Plan {display(fiber)} • Referans ≥ {display(minimum)} • {status}",
            "source": f"ADA 2027 · Tablo 5.2 · 5.24 (B) · ≥ {FIBER_PER_1000} g lif/1000 kcal",
            "url": LINKS["ada27_nutrition"],
            "note": "KH toplam karbonhidrattır. Hedefler elle girilir. Fark = plan − hedef. "
                    "— Eksik veri veya girilmemiş hedef. İnsülin dozu ve glisemik yanıt hesaplanmaz."}


def diabetes_menu(ask, plan):
    day = analyze_day(plan)
    print("39 Diyabet • Aktif vakadan bağımsız kurgusal eğitim örneği")
    for i, entry in enumerate(plan, 1):
        print(i, entry.at, entry.name)
        for line in entry.lines:
            print(line.item.label, line.grams, "g")
    profile = ask("1 Tip 1   2 Tip 2")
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
    result = diabetes_result(plan, day, scenario)
    print(result["title"])
    print(" | ".join(result["headers"]))
    for row in result["rows"]:
        print(" | ".join(row))
    print("Gün toplamı | Plan | Hedef | Fark")
    for row in result["totals"]:
        print(" | ".join(row))
    for key in ("fiber", "source", "url", "note"):
        print(result[key])
