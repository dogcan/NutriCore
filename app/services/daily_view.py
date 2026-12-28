"""Session-only daily plan. Menu 33 remains a separate meal draft."""
from app.engine.daily import Entry, move_line, validate_details
from app.services.calculations import PlanReport
from app.services.integrated_view import fmt
from app.services.meal_view import meal_menu


def index(ask, label, items):
    value = int(ask(label))
    if not 1 <= value <= len(items):
        raise ValueError("Listedeki numaralardan birini seç.")
    return value - 1


def report(entries, full=False):
    day = PlanReport(entries).day
    print("Öğün                          kcal         KH (g)     Protein (g)       Yağ (g)    Enerji payı")
    for i, (entry, meal) in enumerate(zip(entries, day.meals, strict=True)):
        values = {n.code: fmt(n.value) for n in meal.nutrients}
        share = "—" if day.energy_shares is None else f"%{day.energy_shares[i]:.1f}"
        title = f"{i+1}. {entry.at} {entry.name}"
        print(f"{title:<24}" + "".join(f"{values.get(k, '—'):>14}"
              for k in ("energy", "carb_total", "protein", "fat")) + f"{share:>14}")
    print(f"Gün toplamı • {day.grams:.2f} g • ≥ bilinen katkı • — bilinmiyor")
    if day.energy_shares is None:
        print("Enerji eksik veya toplam sıfır. Öğün yüzdeleri hesaplanmadı.")
    print(f"{'Öge (birim)':<35}{'Toplam':>14}   Tam öğün   Eksik öğün no.")
    for n in day.nutrients:
        if not full and n.code not in ("energy", "carb_total", "protein", "fat", "fiber", "water"):
            continue
        v = n.value
        gaps = ", ".join(map(str, v.gaps))
        print(f"{n.name + ' (' + n.unit + ')':<35}{fmt(v):>14}   {v.size-len(v.gaps)}/{v.size}          {gaps}")


def edit(ask, lines, previous=None):
    name = ask("Öğün adı", previous.name if previous else "")
    at = ask("Saat (SS:DD, isteğe bağlı, - temizler)", previous.at if previous else "")
    at = "" if at == "-" else at
    validate_details(name, at)
    if previous or not lines:
        meal_menu(ask, lines, daily=True)
    return Entry(name, at, tuple(lines))


def daily_menu(ask, plan, draft):
    print("34 Günlük beslenme planı • Aktif oturum taslağı. Çıkışta silinir.")
    while True:
        for i, entry in enumerate(plan, 1):
            print(f"{i}. {entry.at or '--:--'} {entry.name}")
            for j, line in enumerate(entry.lines, 1):
                print(f"   {j}. {line.item.label} • {line.grams:.2f} g")
        if plan:
            report(plan)
        print("1 Yeni öğün   2 Menü 33 taslağını kopyala   3 Düzenle   4 Sil")
        print("5 Öğün kopyala   6 Satır taşı   7 Sırayı değiştir   8 Tüm ögeler   9 Planı temizle   0 Geri")
        op = ask("Plan işlemi")
        if op in ("", "0"):
            return
        try:
            candidate = plan.copy()
            if op == "1":
                candidate.append(edit(ask, []))
            elif op == "2":
                if not draft:
                    raise ValueError("Menü 33 taslağı boş.")
                candidate.append(edit(ask, draft.copy()))
            elif op in ("3", "4", "5", "6", "7"):
                pos = index(ask, "Öğün numarası", plan)
                entry = plan[pos]
                if op == "3":
                    candidate[pos] = edit(ask, list(entry.lines), entry)
                elif op == "4":
                    if ask("Öğün silinsin mi? e/h", "h").lower() == "e":
                        candidate.pop(pos)
                elif op == "5":
                    candidate.append(edit(ask, list(entry.lines)))
                elif op == "6":
                    row = index(ask, "Satır numarası", entry.lines)
                    dest = index(ask, "Hedef öğün", plan)
                    if len(entry.lines) == 1 and ask("Boşalan öğün silinecek. Devam? e/h", "h").lower() != "e":
                        continue
                    candidate = move_line(plan, pos, dest, row)
                else:
                    dest = index(ask, "Yeni sıra", plan)
                    candidate.insert(dest, candidate.pop(pos))
            elif op == "8":
                report(plan, full=True)
                continue
            elif op == "9":
                if ask("Plan temizlensin mi? e/h", "h").lower() == "e":
                    candidate.clear()
            else:
                raise ValueError("Listeden bir işlem seç.")
            if candidate:
                PlanReport(candidate)
            plan[:] = candidate
        except (ValueError, ArithmeticError) as exc:
            print("Plan değiştirilmedi.", exc)
