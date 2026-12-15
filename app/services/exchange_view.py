"""Preview a replacement before updating the session plan."""
from dataclasses import replace
import sqlite3

from app.database.catalog import read_catalog
from app.database.meal import food_item
from app.engine.daily import analyze_day
from app.engine.exchange import PORTIONS, alternatives, positive, propose
from app.references import LINKS
from app.services.daily_view import index
from app.services.integrated_view import fmt
from app.services.recipe_view import select_fdc


def choose(ask, db, line):
    mode = ask("1 Enerji veya tek öge eşleştir   2 Klasik değişim grubu")
    if mode == "1":
        choices = list(positive(line.item).values())
        if not choices:
            raise ValueError("Tam ve pozitif öge değeri bulunamadı.")
        for i, n in enumerate(choices, 1):
            print(i, n.name, fmt(line.scaled(n.value)), n.unit)
        selected = choices[index(ask, "Eşleştirilecek öge", choices)]
        target = food_item(db, select_fdc(db, ask))
        print("Yalnız seçilen öge eşleştirilir •", selected.name)
        return propose(line, target, selected.code), selected.code
    if mode != "2":
        raise ValueError("Yöntem olarak 1 veya 2 seç.")
    keys = alternatives(line.item)
    group, grams = PORTIONS[line.item.fdc]
    print("KSÜ DIY.PL.001 • 25.12.2015 • Rev. 0", LINKS["ksu_exchange"])
    print(f"{group} grubu • {grams} g/değişim • {line.grams / grams:.4f} değişim")
    print("USDA eşleştirmeleri NutriCore örnekleridir. Hazırlama biçimini kontrol et.")
    options = [food_item(db, key) for key in keys]
    for i, item in enumerate(options, 1):
        print(i, item.label, PORTIONS[item.fdc][1], "g/değişim")
    return propose(line, options[index(ask, "Alternatif", options)]), None


def differences(before, after, selected, full):
    old = {n.code: n for n in before}
    new = {n.code: n for n in after}
    print("Gün toplamı • önce → sonra • fark • ≥ bilinen katkı • — bilinmiyor")
    for code, n in (old | new).items():
        if not full and code not in ("energy", "carb_total", "protein", "fat", selected):
            continue
        left = old[code].value if code in old else None
        right = new[code].value if code in new else None
        delta = "—"
        if left and right and left.complete_amount is not None and right.complete_amount is not None:
            delta = f"{right.amount - left.amount:+.4f}"
        print(n.name, n.unit, fmt(left) if left else "—", "→", fmt(right) if right else "—", delta)


def exchange_menu(ask, plan):
    before = analyze_day(plan)
    for i, entry in enumerate(plan, 1):
        print(i, entry.at, entry.name)
    pos = index(ask, "Öğün", plan)
    entry = plan[pos]
    lines = list(entry.lines)
    for i, line in enumerate(lines, 1):
        print(i, line.item.label, line.grams, "g")
    row = index(ask, "Değiştirilecek satır", lines)
    original = lines[row]
    try:
        with read_catalog() as db:
            replacement, selected = choose(ask, db, original)
    except (sqlite3.Error, OSError) as exc:
        raise ValueError("Besin kataloğu okunamadı.") from exc
    lines[row] = replacement
    candidate = list(plan)
    candidate[pos] = replace(entry, lines=tuple(lines))
    after = analyze_day(candidate)
    print(original.item.label, original.grams, "g →", replacement.item.label, replacement.grams, "g")
    differences(before.nutrients, after.nutrients, selected, ask("Tüm ögeler? e/h", "h") == "e")
    print("Klinik eşdeğerlik garanti edilmez. Alerji, tercih, kültür ve bütçeyi ayrıca değerlendir.")
    if ask("Günlük planda bu satırı değiştir? e/h", "h") == "e":
        plan[:] = candidate
        print("Oturum planı güncellendi.")
    else:
        print("Plan değişmedi.")
