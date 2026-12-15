"""Menu 35. Targets entered here apply only to the current comparison."""
import re
from decimal import Decimal as D

from app.services.calculations import PlanReport
from app.clinical.targets import case_targets
from app.engine.macros import PROFILES
from app.engine.targets import Target
from app.services.integrated_view import fmt


def parse_target(nutrient, text):
    parts = text.strip().replace(",", ".").split()
    if len(parts) not in (1, 2) or any(not re.fullmatch(r"[0-9]{1,12}(?:[.][0-9]{1,8})?", p)
                                       for p in parts):
        raise ValueError("Bir değer veya boşlukla ayrılmış iki sınır gir (en çok 8 ondalık).")
    return Target(nutrient.code, nutrient.unit, D(parts[0]), D(parts[-1]))


def manual_targets(day, ask):
    nutrients = {n.code: n for n in day.nutrients}
    for n in nutrients.values():
        print(f"{n.code:<18} {n.name} ({n.unit})")
    print("Günlük değer veya alt üst sınır gir. Aynı kodu tekrar girerek hedefi değiştir.")
    targets = {}
    while True:
        code = ask("Öge kodu • Enter karşılaştır").strip().lower()
        if not code:
            return tuple(targets.values())
        if code not in nutrients:
            print("Listeden bir kod seç.")
            continue
        n = nutrients[code]
        raw = ask(f"{n.name} ({n.unit}/gün) • ör. 80 veya 75 90 • - kaldır")
        if raw == "-":
            targets.pop(code, None)
            continue
        try:
            targets[code] = parse_target(n, raw)
        except ValueError as exc:
            print("Hedef değiştirilmedi.", exc)


def number(value):
    if value is None:
        return "—"
    if 0 < abs(value) < D("0.0001"):
        return str(value.normalize())
    return format(value, ".4f").rstrip("0").rstrip(".")


def display(rows, plan):
    print("Günlük plan • Fark = plan − hedef veya en yakın sınır. Aralık içinde fark 0.")
    print("Yüzde yalnız pozitif tek hedefte gösterilir. ≥ bilinen katkı • — hesaplanamadı")
    print(f"{'Öge (birim)':<32}{'Plan':>13}{'Hedef':>23}{'Fark':>14}{'Oran %':>11}   Durum")
    for row in rows:
        n, t = row.nutrient, row.target
        goal = number(t.low) if t.low == t.high else f"{number(t.low)}–{number(t.high)}"
        if t.low != t.high and number(t.low) == number(t.high):
            goal = f"{t.low:f}–{t.high:f}"
        planned = fmt(n.value)
        if row.difference and abs(row.difference) < D("0.0001"):
            planned = str(n.value.amount)
            goal = str(t.low) if t.low == t.high else f"{t.low}–{t.high}"
        print(f"{n.name+' ('+n.unit+')':<32}{planned:>13}{goal:>23}"
              f"{number(row.difference):>14}{number(row.percent):>11}   {row.status}")
        if n.value.gaps:
            print("  Eksik öğünler •", ", ".join(f"{i}. {plan[i-1].name}" for i in n.value.gaps))
    print("Sonuçlar planlanan miktarlardır. Gerçek tüketim veya klinik yeterlilik göstermez.")


def target_menu(ask, plan, case, pref, stress):
    if not plan:
        print("Önce Menü 34 ile günlük plan oluştur.")
        return
    report = PlanReport(plan)
    print("35 Günlük hedef karşılaştırması • Eğitim amaçlı")
    for i, entry in enumerate(plan, 1):
        print(i, entry.at, entry.name)
        for line in entry.lines:
            print(f"  {line.item.label} • {line.grams:.2f} g")
    mode = ask("1 Aktif vaka • Menü 21   2 Bağımsız manuel hedefler   Enter geri")
    if mode in ("", "0"):
        return
    if mode == "1":
        targets = case_targets(case, pref, stress=stress)
        print(f"Vaka • {case.name} | Menü 21 • {PROFILES[pref.profile][0]} | KH = toplam karbonhidrat")
        if ask("Plan vakadan bağımsız. Bu planı gösterilen vaka ile karşılaştır? e/h", "h").lower() != "e":
            return
    elif mode == "2":
        print("Manuel hedefler yalnız bu karşılaştırmada kullanılır. Vaka tercihleri değişmez.")
        targets = manual_targets(report.day, ask)
        if not targets:
            return
    else:
        raise ValueError("1 veya 2 seç.")
    display(report.compare_targets(targets), report.entries)
