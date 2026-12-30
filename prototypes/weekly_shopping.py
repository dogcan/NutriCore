"""S14–S15. Renew one fictional day and expand the selected week offline."""
import argparse
from concurrent.futures import CancelledError
from decimal import Decimal
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from app.database import usda
from app.engine.menu_search import SearchControl
from app.engine.menu_shopping import PurchaseBasis
from app.services.menu_week import renew_day, shopping_list, simulate_week
from prototypes.weekly_menu import NAMES, SNACK, WIDE_NAMES, four_meals, schedule


LABELS = {**NAMES, **WIDE_NAMES, **SNACK, "172420": "Çiğ mercimek", "170000": "Çiğ soğan",
          "170393": "Çiğ havuç", "173468": "Sofra tuzu", "174158": "Şişe suyu",
          "169230": "Çiğ sarımsak"}


def show_change(before, after):
    print(f"\n{after.day} yenilendi. Diğer altı gün sabit.")
    for old, new in zip(before.candidate.entries, after.candidate.entries, strict=True):
        if old == new:
            continue
        print(new.at, new.name)
        for label, entry in (("Önce", old), ("Sonra", new)):
            print(" ", label, "·", ", ".join(
                f"{LABELS.get(line.item.fdc, line.item.label.split(' • ')[0])} {line.grams:g} g"
                for line in entry.lines))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Kurgusal hafta ve alışveriş listesi")
    parser.add_argument("--gun", type=int, choices=range(8), default=7,
                        help="Yenilenecek gün (1–7), ilk haftayı korumak için 0. Varsayılan 7.")
    parser.add_argument("--izle", metavar="FDC", help="Bir malzemenin günlük katkılarını göster.")
    parser.add_argument("--sure", type=float, metavar="SANİYE", help="Katalog hazırlığı sonrası süre sınırı.")
    args = parser.parse_args(argv)
    if args.sure is not None and (not isfinite(args.sure) or args.sure <= 0):
        parser.error("Süre pozitif ve sonlu olmalı.")
    with TemporaryDirectory() as folder:
        request, exercise = four_meals(Path(folder))
    days = tuple(schedule(request, exercise))
    # A made-up measurement to exercise the conversion, never a catalog default.
    oats = next(key for key in request.allowed if key[0] == "173904")
    basis = PurchaseBasis(*oats, Decimal(100), Decimal(100), "Kurgusal yulaf ölçümü", Decimal(250))
    control = SearchControl(deadline=None if args.sure is None else monotonic() + args.sure)
    try:
        initial = simulate_week(days, control=control)
        updated = initial
        if args.gun:
            index = args.gun - 1
            updated = renew_day(initial, days, day=days[index].day, control=control)
        rows = shopping_list(updated, days, bases=(basis,), control=control)
    except (CancelledError, TimeoutError, ValueError) as exc:
        parser.exit(1, f"{exc} Liste oluşturulmadı.\n")
    except KeyboardInterrupt:
        parser.exit(130, "Arama iptal edildi. Liste oluşturulmadı.\n")

    print("S14–S16 · Kurgusal eğitim örneği · Beslenme önerisi değildir.")
    print("USDA FoodData Central · SR Legacy 2018-04 · CC0 1.0 ·", usda.URL)
    if args.gun:
        show_change(initial[index], updated[index])
    print(f"\n{days[0].day} – {days[-1].day} · {len(rows)} malzeme")
    print("Net miktarlar katalogdaki hazırlama biçimindedir. Plan dışı tuz listede yoktur.")
    print("Yalnız yulaf için kurgusal 1:1 dönüşüm ve 250 g paket kullanıldı. — veri yok.")
    print(f"{'FDC':7} {'Malzeme':35} {'Net g':>9} {'Alım g':>9} {'Paket':>6}")
    for row in rows:
        raw = "—" if row.raw_g is None else f"{row.raw_g:.2f}"
        packs = "—" if row.packages is None else str(row.packages)
        print(f"{row.fdc:7} {LABELS[row.fdc]:35} {row.net_g:9.2f} {raw:>9} {packs:>6}")
    if args.izle is not None:
        for row in rows:
            if row.fdc == args.izle:
                print(f"\n{LABELS[row.fdc]} · {row.source} · {row.net_g} g")
                for c in row.contributions:
                    origin = f"Tarif {c.recipe_id} v{c.revision}" if c.recipe_id else "Doğrudan"
                    print(c.day, c.meal, f"· Satır {c.line} · {origin} · {c.net_g} g")
                break
        else:
            print("Bu FDC kimliği seçilen haftada yok.")


if __name__ == "__main__":
    main()
