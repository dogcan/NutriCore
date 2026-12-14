import sqlite3
from app.database.catalog import catalog
from app.database.recipes import setup, load, soup
from app.engine.cooking import METHODS, compare, ingredients, options


def cooking_menu(ask):
    try:
        with catalog() as db:
            setup(db)
            op = ask("29 Pişirme • 1 Örnek çorba   2 Kayıtlı tarif   Enter geri")
            if not op:
                return
            if op == "1":
                r = soup(db)
                choices = ["0502", "3776", "3456", "0", "0", "0"]
                print("Ders varsayımı • 15–20 dk haşlama, suyu tüketiliyor. Yağ, tuz ve su girdileri korunuyor.")
            elif op == "2":
                rows = db.execute("SELECT id,name FROM recipes ORDER BY id").fetchall()
                if not rows:
                    print("Önce Menü 28 ile tarif kaydet.")
                    return
                for key, title in rows:
                    print(key, title)
                r = load(db, int(ask("Tarif numarası")))
                choices = []
                print("Süzülen suyu ve atılan yağı hesaba katma. Yalnız yemeğe geçen miktarları kullan.")
                print("Pişmiş girdiye ikinci kez kayıp uygulanmaz. Ek işlem varsa ve karşılığı yoksa ? seç.")
                for fdc, name, grams in ingredients(db, r):
                    print(name, grams, "g")
                    for key in options(fdc):
                        print(key, METHODS[key])
                    choices.append(ask("Kod • 0 değişmeden kullan   ? bilinmiyor", "?"))
            else:
                raise ValueError("1 veya 2 seç.")
            print(f"{r.name} | {r.raw:f} → {r.final:f} g | Verim %{100*r.final/r.raw:.2f}")
            print(f"Net fark {r.final-r.raw:+f} g | {r.servings} × {r.final/r.servings:.2f} g")
            print("Net farktan su kaybı veya yağ emilimi hesaplanamaz.")
            print("USDA Release 6 • Yaklaşık grup eşlemesi • 05 baklagil, 34 kök, 37 diğer sebze")
            for i, ((_, name, _), key) in enumerate(zip(ingredients(db, r), choices), 1):
                print(i, name, key, METHODS.get(key, "Değişmedi varsayımı" if key == "0" else "Bilinmiyor"))
            labels = {k: f"{n} ({u})" for k,n,u in db.execute("SELECT code,name,unit FROM nutrients")}
            print(f"{'Öge':<28}{'Girdi':>12}{'Son toplam':>12}{'Son 100 g':>12}{'Porsiyon':>12}")
            for key, before, values, gaps, unknown in compare(db, r, choices):
                line = f"{labels.get(key,key):<28}"
                line += f"{before:12.4f}" if before is not None else f"{'—':>12}"
                if values is None:
                    print(line, " Bilinmiyor", "• eksik veri" if gaps else "", *gaps,
                          "• işlem belirsiz" if unknown else "", *unknown)
                else:
                    print(line + "".join(f"{v:12.4f}" for v in values))
            print("Eğitim tahmini • Kayıt değiştirilmedi. Eksik vitaminler için 26 → 1 kontrolü.")
    except (ValueError, OSError, sqlite3.Error) as exc:
        print("Analiz yapılamadı.", exc)
