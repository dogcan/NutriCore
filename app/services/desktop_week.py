"""Stateless seven-day selection for the desktop editor."""
from datetime import date
import re

from app.clinical.laboratory import stamp
from app.database import usda
from app.engine.daily import analyze_day
from app.engine.menu_shopping import PurchaseBasis, ingredients
from app.engine.optimization import parse
from app.services import workspace
from app.services.desktop_plan import target_decimal
from app.services.menu_week import WeekConflict, dated_week, shared_week


def ingredient_names(db, entries):
    """Match recipe components to the same catalog release and preparation."""
    names = {}
    for entry in entries:
        for line in entry.lines:
            item = line.item
            if item.fdc:
                names[item.fdc, item.source] = item.label.split(" • FDC ")[0]
            for code, source, _ in item.ingredients:
                if (code, source) not in names:
                    row = db.execute("""
                        SELECT f.name FROM foods f JOIN sources s ON s.id=f.source_id
                        WHERE f.external_id=? AND s.provider=? AND s.release=?
                        AND s.provider || ' ' || s.release || ' • ' || f.preparation=?
                    """, (code, *usda.SOURCE, source)).fetchone()
                    names[code, source] = row[0] if row else "Kayıtlı malzeme"
    return names


def _display(grams):
    if grams * 100 < 1:
        return "<0.01"
    prefix = "≈" if (grams * 100).denominator != 1 else ""
    return f"{prefix}{grams:.2f}"


def _package_price(price, packages):
    """Use integer kuruş and transmit strings even for totals beyond JS safe integers."""
    fields = {"amount", "currency", "date", "region", "source"}
    if packages is None:
        raise ValueError("Paket fiyatı için bir paketteki çiğ ürün gramını gir.")
    if (not isinstance(price, dict) or price.keys() != fields
            or not all(isinstance(v, str) for v in price.values()) or price["currency"] != "TRY"):
        raise ValueError("Paket fiyatını TL olarak tarih, bölge ve kaynakla birlikte gir.")
    region, source = price["region"].strip(), price["source"].strip()
    if not all(v and v.isprintable() and len(v) <= 100 for v in (region, source)):
        raise ValueError("Fiyat bölgesi ve kaynağı için 1–100 yazdırılabilir karakter kullan.")
    amount = re.fullmatch(r"([0-9]{1,9})(?:[.,]([0-9]{1,2}))?", price["amount"])
    if not amount:
        raise ValueError("Paket fiyatı için en çok 9 tam ve 2 ondalık basamak kullan. Eksi değer girme.")
    cents = 100 * int(amount[1]) + int((amount[2] or "").ljust(2, "0"))
    return dict(currency="TRY", date=stamp(price["date"]).isoformat(), region=region, source=source,
                unitCents=str(cents), totalCents=str(cents * packages))


def purchase(days, basis):
    """Use the verified week, never a shopping total supplied by the UI."""
    fields = {"fdc", "source", "net", "raw", "package", "evidence"}
    if (not isinstance(basis, dict) or basis.keys() - {"price"} != fields
            or not all(isinstance(basis[key], str) for key in fields)):
        raise ValueError("Malzeme ve satın alma ölçümünü kontrol et.")
    evidence = basis["evidence"].strip()
    if not evidence or len(evidence) > 160 or not evidence.isprintable():
        raise ValueError("Ölçüm dayanağını 1–160 yazdırılabilir karakterle belirt.")
    conversion = PurchaseBasis(basis["fdc"], basis["source"], parse(basis["net"]), parse(basis["raw"]),
                               evidence, parse(basis["package"]) if basis["package"] else None)
    for item in ingredients(days, bases=(conversion,)):
        if item.basis is not None:
            raw = item.raw_g
            packages = item.packages
            result = dict(fdc=item.fdc, source=item.source, grams=str(item.net_g), rawGrams=str(raw),
                          rawDisplay=_display(raw), packages=str(packages) if packages is not None else None,
                          net=target_decimal(conversion.net_g), raw=target_decimal(conversion.raw_g),
                          package=target_decimal(conversion.package_g) if conversion.package_g is not None else "",
                          evidence=evidence)
            if "price" in basis:
                result["price"] = _package_price(basis["price"], packages)
            return result
    raise ValueError("Bu besin, kaynak ve hazırlama biçimi haftanın alışveriş listesinde bulunamadı.")


def _shopping(days, names, labels):
    rows = []
    for item in ingredients(days):
        name = labels.get(item.fdc, names[item.fdc, item.source])
        parts = [dict(date=c.day.isoformat(), meal=c.meal, line=c.line, recipe=c.recipe_id,
                      revision=c.revision, grams=str(c.net_g)) for c in item.contributions]
        grams = item.net_g
        rows.append(dict(fdc=item.fdc, name=name, source=item.source, grams=str(grams),
                         display=_display(grams), parts=parts))
    return rows


def archived(batch):
    """Derive all quantities from the seven saved versions, even without a catalog."""
    days, names, snapshots = [], {}, []
    for row in batch:
        plan = row.content
        snapshots.append((plan.day, plan.entries))
        meals = []
        for entry in plan.entries:
            lines = []
            for line in entry.lines:
                item = line.item
                if item.fdc:
                    names[item.fdc, item.source] = item.label.split(" • FDC ")[0]
                for code, source, _ in item.ingredients:
                    names.setdefault((code, source), f"FDC {code}")
                lines.append(dict(name=item.label, grams=target_decimal(line.grams)))
            meals.append(dict(name=entry.name, at=entry.at, lines=lines))
        totals = {n.code: target_decimal(n.value.complete_amount)
                  for n in analyze_day(plan.entries).nutrients
                  if n.code in ("energy", "protein", "carb_total", "fat") and n.value.complete_amount is not None}
        targets = {t.code: dict(low=target_decimal(t.low), high=target_decimal(t.high)) for t in plan.targets}
        days.append(dict(id=row.id, date=plan.day.isoformat(), meals=meals, totals=totals, targets=targets))
    return dict(days=days, shopping=_shopping(snapshots, names, {}))


def generate(payload, results, render, digest, names, labels, control):
    dates = [date.fromisoformat(day) for day in results]
    pools = [r.candidates for r in results.values()]
    shared = all(pool is pools[0] for pool in pools)
    main = payload["scenario"]["mainMeal"]
    action = payload["action"]
    previous = None
    if action != "menu_week":
        previous = payload["selection"]
        index = payload.get("index")
        needs_day = action in ("menu_week_apply", "menu_week_renew")
        if previous is None or (needs_day and (type(index) is not int or not 0 <= index < 7)):
            raise ValueError("Haftadan bir gün seç.")
    held = payload.get("heldDates", [])
    if action in ("menu_week_rotate", "menu_week_renew"):
        if (not isinstance(held, list) or len(held) >= 7
                or any(not isinstance(d, str) or d not in results for d in held) or len(set(held)) != len(held)):
            raise ValueError("Sabit günleri kontrol et. En az bir gün serbest kalmalı.")
        if action == "menu_week_renew" and dates[index].isoformat() in held:
            raise ValueError("Yenilemeden önce bu günü serbest bırak.")

    def explain(conflict):
        affected = ", ".join(dates[i].isoformat() for i in conflict.days) or "Hafta geneli"
        return f"{affected} · {payload['meals'][main]['name']} · {conflict}"

    options = dict(max_repeats=payload["scenario"].get("maxRepeats", 4), control=control)
    try:
        if shared:
            order = shared_week(pools[0], main, previous=previous, **options)
        else:
            order = dated_week(pools, main, previous=previous, **options)
    except WeekConflict as exc:
        raise ValueError(explain(exc)) from exc

    def build(indices):
        choices = [pool[i] for pool, i in zip(pools, indices, strict=True)]
        candidates = [dict(render(c, result.request, d), date=d)
                      for (d, result), c in zip(results.items(), choices, strict=True)]
        rows = _shopping(((d, c.entries) for d, c in zip(dates, choices, strict=True)), names, labels)
        token = digest(["week", indices, candidates, rows])
        control.check()
        return dict(selection=indices, candidates=candidates, shopping=rows, token=token)

    week = build(order)
    if previous is None:
        return week
    if week["token"] != payload.get("token"):
        raise ValueError("Haftalık önizleme veya katalog değişti. Haftayı yeniden oluştur.")
    if action == "menu_week_purchase":
        days = ((d, pool[i].entries) for d, pool, i in zip(dates, pools, order, strict=True))
        result = purchase(days, payload.get("basis"))
        control.check()
        return result
    if action == "menu_week_save":
        days = [(d, result.candidates[i].entries, result.request.targets)
                for d, result, i in zip(dates, results.values(), order, strict=True)]
        first, created = workspace.store_week(payload["client"], payload["case"], payload.get("title"),
                                              days, control)
        return dict(id=first, created=created)
    if action == "menu_week_apply":
        day = week["candidates"][index]
        return dict(meals=day["meals"], date=day["date"])
    # A single-day renewal holds the six other dates, even when they aren't pinned in the UI.
    single = action == "menu_week_renew"
    fixed = (frozenset(range(7)) - {index} if single else
             frozenset(i for i, d in enumerate(results) if d in held))
    try:
        updated = dated_week(pools, main, previous=order, held=fixed, require_change=True, **options)
    except WeekConflict as exc:
        control.check()
        detail = explain(exc)
        if len(fixed) < 6 and len(exc.days) == 1:
            detail += " Bu günü sabitleyip diğer günleri yenilemeyi deneyebilirsin."
        reason = "Diğer altı güne uyan yeni içerik yok." if single else "Serbest günlerin tümü birlikte değiştirilemedi."
        return dict(week, notice=f"{reason} Hafta korundu. {detail}")
    notice = ("Seçilen gün ve alışveriş listesi yenilendi. Diğer altı gün korundu." if single else
              f"{7-len(fixed)} gün yenilendi. Alışveriş listesi yeniden hesaplandı.")
    return dict(build(updated), notice=notice)
