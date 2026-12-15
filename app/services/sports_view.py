from app.clinical import sports
from app.engine.daily import analyze_day
from app.references import LINKS
from app.services.profile_view import show


def options():
    return {"scope": sports.SCOPE, "matched": sports.MATCH, "profiles": {
        k: {"title": row[0], "eligible": sports.CHECK, "fields": sports.FIELDS}
        for k, row in sports.LOADS.items()}}


def result(entries, day, data):
    out = sports.evaluate(entries, day, data)
    title, lo, hi = sports.LOADS[data["profile"]]
    daily = []
    for label, key in (("Kullanılabilir KH", "carbs"), ("Protein", "protein")):
        amount, per, lower, upper, state, goal, diff = out[key]
        daily.append([label, show(amount), show(None if per is None else round(per, 3)),
                      f"{show(lower)}–{show(upper)}", state, show(goal), show(diff)])
    meals = [[name, at, phase, *map(show, values)] for name, at, phase, *values in out["meals"]]
    meals.append(["Gün", "—", "—", *map(show, out["totals"])])
    return {"title": f"{title} · {out['minutes']} dk · {data['kg']} kg",
            "tables": [
                {"caption":"Günlük karşılaştırma", "headers":["Öge","g","g/kg","Referans (g)","Durum",
                                                            "Kişisel (g)","Fark (g)"],"rows":daily},
                {"caption":"Antrenman ve öğünler (g)", "headers":["Öğün","Saat","Zaman","Toplam KH",
                           "Kullanılabilir KH","Protein","Lösin","BCAA"], "rows":meals}],
            "notes":[f"KH {lo}–{hi} g/kg/gün · Murray ve Rosenbloom 2018 Tablo 3. "
                     "Protein 1,4–2 g/kg/gün · ISSN 2017, madde 2.",
                     "— Eksik veri veya girilmemiş hedef. Toplam KH kullanılabilir KH yerine geçmez. "
                     "BCAA için lösin, izolösin ve valin birlikte gerekir.",
                     "Fark = plan − kişisel hedef. Yük kullanıcı beyanıdır. Eğitim karşılaştırmasıdır. "
                     "Enerji yeterliliği veya performans tahmini yapılmaz."],
            "sources":[LINKS["sport_cho"], LINKS["sport_protein"]]}
