from app.engine.optimization import FIELDS, optimize
from app.services.profile_view import show

CONFIRM = ("Kurgusal günün hedeflerini, gramları, alerji ve intoleransları, tercihleri, "
           "bütçeyi, kültürel ve mutfak koşullarını kontrol ettim.")
HEADINGS = {k:f"{name} ({unit})" + {"na":" üst sınır ≤", "fiber":" alt sınır ≥"}.get(k,"")
            for k,(name,unit) in FIELDS.items()}


def preview(entries, data):
    plan, before, after, goals, count = optimize(entries, data)
    changes = []
    index = 0
    for meal, proposed in zip(entries, plan, strict=True):
        for line, candidate in zip(meal.lines, proposed.lines, strict=True):
            if line.grams != candidate.grams:
                changes.append({"index":index, "meal":meal.name, "label":line.item.label,
                                "before":show(line.grams), "grams":show(candidate.grams)})
            index += 1
    rows = []
    for n, m in zip(before.nutrients, after.nutrients, strict=True):
        if n.code not in FIELDS:
            continue
        old, new = n.value.complete_amount, m.value.complete_amount
        goal = goals.get(n.code)
        state = "—"
        if goal is not None:
            if n.code in ("na", "fiber"):
                state = "Sınır sağlandı"
            else:
                state = "Yaklaştı" if abs(new-goal) < abs(old-goal) else (
                    "Uzaklaştı" if abs(new-goal) > abs(old-goal) else "Aynı sapma")
        rows.append([HEADINGS[n.code] if goal else f"{n.name} ({n.unit})",show(old),show(new),show(goal),state])
    note = ("Önizleme • Tek tek hedefler uzaklaşabilir. Tüm ögeleri ve uygunluğu ayrıca kontrol et."
            if changes else "Bu seçeneklerle daha iyi bir plan bulunamadı.")
    return plan, {"changes":changes, "rows":rows, "note":note, "count":count}


def menu(ask, plan):
    if not plan:
        raise ValueError("Önce günlük plan oluştur.")
    print("43 Akıllı menü optimizasyonu • Önizleme • Günlük hedefler isteğe bağlı")
    print("Enerji ve makroların göreli fark kareleri toplamı küçültülür. Sodyum ve lif bağlayıcıdır.")
    goals = {k:ask(label) for k,label in HEADINGS.items()}
    print("İzin verilen alternatif gramları boşlukla ayır. Boş bırakırsan miktar sabit kalır.")
    allowed = []
    for entry in plan:
        for line in entry.lines:
            allowed.append(ask(f"{entry.name} • {line.item.label} • {show(line.grams)} g"))
    if ask(CONFIRM + " e/h", "h") != "e":
        print("Plan değişmedi.")
        return
    candidate, result = preview(plan, dict(targets=goals, allowed=allowed, confirmed=True))
    print(result["count"], "kombinasyon •", result["note"])
    for change in result["changes"]:
        print(change["meal"],change["label"],change["before"],"→",change["grams"],"g")
    print("Öge | Önce | Sonra | Hedef | Durum • — Veri veya hedef yok")
    for row in result["rows"]:
        print(" | ".join(row))
    if result["changes"] and ask("Önizlemeyi oturum planına uygula? e/h","h") == "e":
        plan[:] = candidate
        print("Oturum planı güncellendi.")
    else:
        print("Plan değişmedi.")
