"""Shared plan review for console and desktop."""
from decimal import Decimal

from app.clinical import plan_profiles as clinical
from app.engine.daily import analyze_day
from app.references import LINKS

LABELS = {"na":"Sodyum (mg)", "sfa":"Doymuş yağ (g)", "energy":"Enerji (kcal)", "fiber":"Lif (g)"}


def options():
    return {"scope": clinical.SCOPE, "matched": clinical.MATCH,
            "profiles": {key: {"title": title, "eligible": check, "fields": fields}
                         for key, (title, check, fields, _) in clinical.PROFILES.items()}}


def show(value):
    if value is None:
        return "—"
    if isinstance(value, Decimal):
        return format(value.normalize(), "f").replace(".", ",")
    return str(value).replace(".", ",")


def result(entries, day, data):
    rows, notes = clinical.evaluate(day, data)
    key = data["profile"]
    title, _, _, sources = clinical.PROFILES[key]
    focus = clinical.FOCUS[key]
    details = []
    for index, (entry, meal) in enumerate(zip(entries, day.meals, strict=True), 1):
        known = clinical.amount(meal, focus)
        details.append([str(index), entry.at or "—", entry.name, show(known)])
    if any(row[-1] == "—" for row in details):
        notes.append("Eksik öğünler — ile işaretlendi. Tüm ögeler bölümünden veri kapsamını kontrol et.")
    return {"title": f"{title} · {data['age']} yaş",
            "tables": [{"caption":"Günlük plan", "headers":["Öge", "Değer", "Referans", "Durum"],
                        "rows":[[name, show(value), show(ref), state] for name, value, ref, state in rows]},
                       {"caption":"Öğün katkıları", "headers":["Sıra", "Saat", "Öğün", LABELS[focus]], "rows":details}],
            "notes": notes + ["Kurgusal eğitim karşılaştırmasıdır. Klinik uygunluk, tanı veya tedavi sonucu vermez."],
            "sources":[LINKS[source] for source in sources]}


def menu(ask, plan, *, sport=False):
    day = analyze_day(plan)
    if sport:
        from app.services import sports_view
        config, calculate = sports_view.options(), sports_view.result
        print("42 Sporcu beslenmesi • Aktif vakadan bağımsız")
    else:
        config, calculate = options(), result
        print("40 Klinik plan karşılaştırması • Aktif vakadan bağımsız")
    for entry in plan:
        print(entry.at, entry.name, "•", ", ".join(line.item.label for line in entry.lines))
    items = list(config["profiles"].items())
    for i, (_, profile) in enumerate(items, 1):
        print(i, profile["title"])
    index = int(ask("Profil numarası"))
    if not 1 <= index <= len(items):
        raise ValueError("Listeden profil seç.")
    key, profile = items[index - 1]
    data = {"profile":key, "age":ask("Yaş")}
    for flag, label in (("scope",config["scope"]), ("eligible",profile["eligible"]), ("matched",config["matched"])):
        if ask(label + " e/h", "h").lower() != "e":
            print("Kapsam doğrulanmadı.")
            return
        data[flag] = True
    for field, label in profile["fields"].items():
        data[field] = ask(label)
    report = calculate(plan, day, data)
    print(report["title"])
    for table in report["tables"]:
        print(table["caption"])
        print(" | ".join(table["headers"]))
        for row in table["rows"]:
            print(" | ".join(row))
    for line in report["notes"] + report["sources"]:
        print(line)
