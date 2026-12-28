"""Menu 33. The draft belongs to the current session, not a patient."""
import sqlite3
from dataclasses import replace

from app.database.catalog import read_catalog
from app.database.meal import cooked_item, food_item, recipe_item
from app.database.portions import multiply
from app.database.recipes import load
from app.engine.meal import Line, analyze
from app.services.calculations import meal_report
from app.services.integrated_view import fmt, select_analysis
from app.services.recipe_view import ingredient

SUMMARY = {"energy", "protein", "fat", "carb_total", "carb_available", "fiber",
           "water", "na", "k", "ca", "fe", "leu", "ile", "val"}


def quantity(item, ask):
    unit = ask("1 Net gram   2 Porsiyon", "2")
    if unit == "1":
        return Line(item, multiply(ask("Servis edilen gram"), "1"))
    if unit != "2":
        raise ValueError("1 veya 2 seç.")
    print(f"1 porsiyon = {item.serving_grams:.2f} g")
    count = multiply(1, ask("Porsiyon sayısı (örn. 1/2 veya 1,5)", "1"))
    return Line(item, count, "porsiyon")


def add_line(op, ask):
    with read_catalog() as db:
        if op == "1":
            fid, grams = ingredient(db, ask)
            fdc = db.execute("SELECT external_id FROM foods WHERE id=?", (fid,)).fetchone()[0]
            return Line(food_item(db, fdc), grams)
        tables = {name for name, in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if op == "2":
            choices = db.execute("SELECT id,name,revision FROM recipes ORDER BY name").fetchall() if "recipes" in tables else []
            if not choices:
                raise ValueError("Önce Menü 28 ile tarif kaydet.")
            for key, name, revision in choices:
                print(key, name, "• sürüm", revision)
            recipe = load(db, int(ask("Tarif ID")))
            print("Girdilerin korunduğu varsayılır. Pişirme için 3 seçeneğini kullan.")
            return quantity(recipe_item(db, recipe), ask)
        if "card_profiles" not in tables:
            raise ValueError("Önce Menü 31 ile profil kaydet.")
        selection = select_analysis(db, ask)
        if selection is not None:
            recipe, rows, result, methods, source = selection
            if result is not None:
                source += f" • kalan yağ {result.oil_kept:f} g • buharlaşma {result.evaporation:f} g"
            return quantity(cooked_item(recipe, rows, source + " • " + " ".join(methods), db), ask)


def display(lines, full=False):
    report = meal_report(lines)
    meal = report.meal
    mass = f"{meal.grams:.4f}".rstrip("0").rstrip(".")
    print(f"Öğün toplamı {mass if mass != '0' else '<0.0001'} g • {len(lines)} satır")
    print("≥ bilinen katkı • — bilinmiyor • Kapsam = tam verili öğün satırları")
    print(f"{'Öge (birim)':<33}{'Toplam':>14}{'100 g':>14}   Kapsam   Eksik satır")
    for n, density in zip(meal.nutrients, report.per100, strict=True):
        if not full and n.code not in SUMMARY:
            continue
        v = n.value
        gaps = ", ".join(map(str, v.gaps))
        print(f"{n.name + ' (' + n.unit + ')':<33}{fmt(v):>14}{fmt(density.value):>14}"
              f"   {v.size-len(v.gaps)}/{v.size}       {gaps}")
    if len(meal.nutrients) < 81:
        print("Genişletilmiş ögeler için Menü 26. Önceki satırları yeniden ekle.")
    if full:
        print("Satır katkıları • Eksik malzemeler tarifteki sıraya göredir.")
        for i, line in enumerate(lines, 1):
            print(i, line.item.label)
            for n in report.contributions[i - 1]:
                v = n.value
                note = f" • eksik malzeme {v.gaps}" if v.gaps and v.size > 1 else ""
                print(f"  {n.name} {fmt(v)} {n.unit}{note}")


def meal_menu(ask, lines, *, daily=False):
    if daily:
        print("Günlük plan • 0 ile öğünü plana aktar. ! ile düzenlemeyi iptal et.")
    else:
        print("33 Öğün analizi • Aktif oturum taslağı. Program kapanınca silinir.")
    while True:
        for i, line in enumerate(lines, 1):
            print(f"{i}. {line.item.label} | {line.grams:.2f} g")
        if lines:
            display(lines)
        print("1 Besin / ev ölçüsü   2 Kayıtlı tarif   3 Bütünleşik reçete")
        print("4 Miktar değiştir   5 Satır sil   6 Tüm ögeler ve katkılar   7 Temizle   0 Geri")
        op = ask("Öğün işlemi")
        if op in ("", "0"):
            return
        try:
            candidate = lines.copy()
            if op in ("1", "2", "3"):
                line = add_line(op, ask)
                if line is None:
                    continue
                candidate.append(line)
            elif op in ("4", "5"):
                pos = int(ask("Satır numarası"))
                if not 1 <= pos <= len(lines):
                    raise ValueError("Listeden bir satır seç.")
                if op == "5":
                    candidate.pop(pos - 1)
                else:
                    old = lines[pos - 1]
                    candidate[pos - 1] = replace(old, quantity=multiply(ask("Yeni net gram"), "1"), unit="g")
            elif op == "6":
                display(lines, full=True)
                continue
            elif op == "7":
                if ask("Öğündeki tüm satırlar silinsin mi? e/h", "h").lower() == "e":
                    lines.clear()
                continue
            else:
                raise ValueError("Listeden bir işlem seç.")
            if candidate:
                analyze(candidate)
            lines[:] = candidate
        except (ValueError, ArithmeticError, sqlite3.Error, OSError) as exc:
            print("Öğün değiştirilmedi.", exc)
