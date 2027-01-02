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
from app.services.menu_daily import UNITS
from app.services.menu_preview import DISPLAY_LIMIT
from app.services.menu_week import WeekConflict, conflict_coverage, dated_week, replacement_review, shared_week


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


def _conversion(basis):
    fields = {"fdc", "source", "net", "raw", "package", "evidence"}
    if (not isinstance(basis, dict) or basis.keys() - {"price"} != fields
            or not all(isinstance(basis[key], str) for key in fields)):
        raise ValueError("Malzeme ve satın alma ölçümünü kontrol et.")
    evidence = basis["evidence"].strip()
    if not evidence or len(evidence) > 160 or not evidence.isprintable():
        raise ValueError("Ölçüm dayanağını 1–160 yazdırılabilir karakterle belirt.")
    return PurchaseBasis(basis["fdc"], basis["source"], parse(basis["net"]), parse(basis["raw"]),
                         evidence, parse(basis["package"]) if basis["package"] else None)


def purchase(days, basis):
    """Use the verified week, never a shopping total supplied by the UI."""
    conversion = _conversion(basis)
    for item in ingredients(days, bases=(conversion,)):
        if item.basis is not None:
            raw = item.raw_g
            packages = item.packages
            result = dict(fdc=item.fdc, source=item.source, grams=str(item.net_g), rawGrams=str(raw),
                          rawDisplay=_display(raw), packages=str(packages) if packages is not None else None,
                          net=target_decimal(conversion.net_g), raw=target_decimal(conversion.raw_g),
                          package=target_decimal(conversion.package_g) if conversion.package_g is not None else "",
                          evidence=conversion.evidence)
            if "price" in basis:
                result["price"] = _package_price(basis["price"], packages)
            return result
    raise ValueError("Bu besin, kaynak ve hazırlama biçimi haftanın alışveriş listesinde bulunamadı.")


def _measurements(bases, shopping):
    return _read_bases(bases, {(row["fdc"], row["source"]) for row in shopping})


def _read_bases(bases, allowed):
    if not isinstance(bases, list) or len(bases) > len(allowed):
        raise ValueError("Haftalık satın alma ölçümlerini kontrol et.")
    conversions, prices = {}, {}
    for basis in bases:
        conversion = _conversion(basis)
        key = conversion.fdc, conversion.source
        if key not in allowed or key in conversions:
            raise ValueError("Her ölçüm ilgili listedeki tek bir malzeme ve hazırlama biçimine ait olmalı.")
        conversions[key] = conversion
        if "price" in basis:
            price = _package_price(basis["price"], 1 if conversion.package_g else None)
            prices[key] = int(price["unitCents"])
    return tuple(conversions.values()), prices


def _quantities(days, conversions):
    return {(item.fdc, item.source): item for item in ingredients(days, bases=conversions)}


def _quantity(item):
    if item is None:
        return None
    row = dict(grams=str(item.net_g), display=_display(item.net_g))
    if item.basis:
        row.update(rawGrams=str(item.raw_g), rawDisplay=_display(item.raw_g))
        if item.packages is not None:
            row["packages"] = str(item.packages)
    return row


def _week_cost(quantities, prices, names, labels):
    """Sum all priced ingredients in this week, including unchanged rows."""
    known, missing = 0, []
    for key, item in quantities.items():
        if key in prices:
            known += item.packages * prices[key]
        else:
            fdc, source = key
            row = dict(fdc=fdc, source=source, name=labels.get(fdc, names[key]))
            if item.packages is not None:
                row["packages"] = str(item.packages)
            missing.append(row)
    return dict(count=len(quantities), missing=missing, knownCents=str(known),
                totalCents=None if missing else str(known))


def _shopping_impact(before, after, prices, names, labels):
    """Compare whole weeks. Only unchanged quantities cancel without a price."""
    changes, missing, cents = [], 0, 0
    for key in sorted(before.keys() | after.keys()):
        old, new = before.get(key), after.get(key)
        delta = (new.net_g if new else 0) - (old.net_g if old else 0)
        if not delta:
            continue
        fdc, source = key
        row = dict(fdc=fdc, source=source, name=labels.get(fdc, names[key]),
                   before=_quantity(old), after=_quantity(new), increase=delta > 0,
                   grams=str(abs(delta)), display=_display(abs(delta)))
        if key in prices:
            # Ceil each weekly package requirement before subtracting.
            difference = (new.packages if new else 0) - (old.packages if old else 0)
            amount = difference * prices[key]
            row.update(unitCents=str(prices[key]), deltaCents=str(amount))
            cents += amount
        else:
            missing += 1
        changes.append(row)
    return dict(changes=changes, missing=missing, deltaCents=None if missing else str(cents))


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


def _identity(item, labels):
    if item.fdc:
        return dict(fdc=item.fdc, name=labels.get(item.fdc, item.label.split(" • FDC ")[0]))
    return dict(recipe=item.recipe_id, revision=item.recipe_revision, name=item.label)


def _blocked_options(pool, current, main, blocks, dates, labels, control):
    """Show the first example of each group without creating a selectable candidate."""
    def describe(line):
        return dict(**_identity(line.item, labels), grams=target_decimal(line.grams))

    rows = []
    for block in blocks:
        control.check()
        example = pool[block.position]
        changes = []
        for before, after in zip(pool[current].entries, example.entries, strict=True):
            for i, (old, new) in enumerate(zip(before.lines, after.lines, strict=True), 1):
                if (old.item.fdc, old.item.recipe_id) != (new.item.fdc, new.item.recipe_id):
                    changes.append(dict(meal=after.name, row=i, line=describe(new)))
        rows.append(dict(rank=block.position+1, count=block.count, changes=changes, exchange=block.exchange,
                         line=describe(example.entries[main].lines[0]),
                         used=dates[block.used].isoformat() if block.used is not None else None,
                         adjacent=[dates[d].isoformat() for d in block.adjacent],
                         limit=[dates[d].isoformat() for d in block.limit]))
    return rows


def generate(payload, results, render, digest, names, labels, control):
    dates = [date.fromisoformat(day) for day in results]
    pools = [r.candidates for r in results.values()]
    shared = all(pool is pools[0] for pool in pools)
    main = payload["scenario"]["mainMeal"]
    action = payload["action"]
    choosing = action in ("menu_week_options", "menu_week_pick")
    previous = None
    if action != "menu_week":
        previous = payload["selection"]
        index = payload.get("index")
        needs_day = choosing or action in ("menu_week_apply", "menu_week_renew")
        if previous is None or (needs_day and (type(index) is not int or not 0 <= index < 7)):
            raise ValueError("Haftadan bir gün seç.")
    held = payload.get("heldDates", [])
    if choosing or action in ("menu_week_rotate", "menu_week_renew"):
        if (not isinstance(held, list) or len(held) >= 7
                or any(not isinstance(d, str) or d not in results for d in held) or len(set(held)) != len(held)):
            raise ValueError("Sabit günleri kontrol et. En az bir gün serbest kalmalı.")
        if (choosing or action == "menu_week_renew") and dates[index].isoformat() in held:
            raise ValueError("Yenilemeden önce bu günü serbest bırak.")

    def explain(conflict):
        affected = ", ".join(dates[i].isoformat() for i in conflict.days) or "Hafta geneli"
        return f"{affected} · {payload['meals'][main]['name']} · {conflict}"

    options = dict(max_repeats=payload["scenario"].get("maxRepeats", 4), control=control)

    def report(conflict, fixed=None, hint=""):
        days, distinct, rows, ceiling = conflict_coverage(
            conflict, pools, main, previous=previous, held=fixed, **options)
        scope = [dict(date=dates[d].isoformat(), distinct=n, fixed=fixed is not None and d in fixed)
                 for d, n in days]
        mains = []
        for item, positions, count, bound in rows[:7]:
            mains.append(dict(**_identity(item, labels), dates=[dates[d].isoformat() for d in positions],
                              distinct=count, ceiling=bound))
        control.check()
        return dict(kind=conflict.kind, message=str(conflict)+hint, days=scope, distinct=distinct,
                    mains=mains, omitted=len(rows)-len(mains), ceiling=ceiling)

    try:
        if shared:
            order = shared_week(pools[0], main, previous=previous, **options)
        else:
            order = dated_week(pools, main, previous=previous, **options)
    except WeekConflict as exc:
        if payload.get("explainWeek") is True:
            return dict(weekConflict=report(exc))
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
    if choosing:
        explain_options = action == "menu_week_options" and payload.get("explainWeek") is True
        picking_swap = action == "menu_week_pick" and "swapDate" in payload
        pinned = frozenset(i for i, d in enumerate(results) if d in held)
        positions, reasons, blocks, swaps = replacement_review(
            pools, order, index, main, held=pinned, allow_swaps=explain_options or picking_swap, **options)
        day = dates[index].isoformat()
        bases = payload.get("bases", [])
        conversions, prices = _measurements(bases, week["shopping"])
        snapshots = [(d, pool[i].entries) for d, pool, i in zip(dates, pools, order, strict=True)]
        before = _quantities(snapshots, conversions)
        current_cost = _week_cost(before, prices, names, labels)
        extra_bases = payload.get("extraBases", [])
        if extra_bases != []:
            # Only the displayed replacements can introduce new ingredients.
            # The six unchanged dates already belong to the current shopping list.
            additions = ingredients((dates[index], pools[index][p].entries) for p in positions)
            allowed = {(item.fdc, item.source) for item in additions} - before.keys()
            try:
                extra, extra_prices = _read_bases(extra_bases, allowed)
            except ValueError as exc:
                if action == "menu_week_options":
                    return dict(error=str(exc), code="MENU_MEASUREMENT")
                raise
            conversions += extra
            prices.update(extra_prices)
        alternatives, exchanges = [], []
        trials = [(p, None) for p in positions] + [(s.position, s) for s in swaps[:DISPLAY_LIMIT]]
        for position, swap in trials:
            control.check()
            replacement = pools[index][position]
            candidate = render(replacement, results[day].request, day)
            proposed = snapshots.copy()
            proposed[index] = dates[index], replacement.entries
            partner = None
            if swap:
                other_day = dates[swap.other].isoformat()
                other = pools[swap.other][swap.other_position]
                proposed[swap.other] = dates[swap.other], other.entries
                partner = dict(rank=swap.other_position+1, candidate=dict(
                    render(other, results[other_day].request, other_day), date=other_day))
            after = _quantities(proposed, conversions)
            impact = _shopping_impact(before, after, prices, names, labels)
            cost = _week_cost(after, prices, names, labels)
            # Bind the displayed option to the exact week and date, even across shared pools.
            review = [week["token"], day, position, candidate, bases, extra_bases, impact, current_cost, cost]
            key = (digest(["swap", *review, partner, sorted(held)]) if swap
                   else digest(["replacement", *review]))
            if action == "menu_week_pick" and key == payload.get("option") and picking_swap == bool(swap):
                updated = order.copy()
                updated[index] = position
                if swap:
                    if payload["swapDate"] != other_day:
                        raise ValueError("İkinci tarih değişti. Seçenekleri yeniden incele.")
                    updated[swap.other] = swap.other_position
                    return dict(build(updated), notice=f"{day} ve {other_day} içerikleri yer değiştirdi. "
                                "Alışveriş listesi güncellendi. Diğer beş gün korundu.")
                return dict(build(updated), notice=f"{day} ve alışveriş listesi güncellendi. Diğer altı gün korundu.")
            option = dict(key=key, rank=position+1, candidate=dict(candidate, date=day), impact=impact, cost=cost)
            if partner:
                exchanges.append(dict(option, partner=partner))
            else:
                alternatives.append(option)
        control.check()
        if action == "menu_week_pick":
            raise ValueError("Seçenek değişti. Bu günün alternatiflerini yeniden incele.")
        response = dict(date=day, currentRank=order[index] + 1, counts=reasons, currentCost=current_cost,
                        alternatives=alternatives)
        if explain_options:
            blocked = _blocked_options(pools[index], order[index], main, blocks, dates, labels, control)
            response.update(blocked=blocked, meal=payload["meals"][main]["name"],
                            swaps=exchanges, swapCount=len(swaps))
        return response
    if action == "menu_week_purchase":
        days = ((d, pool[i].entries) for d, pool, i in zip(dates, pools, order, strict=True))
        result = purchase(days, payload.get("basis"))
        control.check()
        return result
    if action == "menu_week_save":
        # Search order is transient. Identical snapshots must still deduplicate.
        days = []
        for d, result, i in zip(dates, results.values(), order, strict=True):
            targets = {t.code: t for t in result.request.targets}
            days.append((d, result.candidates[i].entries, tuple(targets[code] for code in UNITS)))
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
        hint = (" Bu günü sabitleyip diğer günleri yenilemeyi deneyebilirsin."
                if len(fixed) < 6 and len(exc.days) == 1 else "")
        reason = "Diğer altı güne uyan yeni içerik yok." if single else "Serbest günlerin tümü birlikte değiştirilemedi."
        notice = f"{reason} Hafta korundu."
        if payload.get("explainWeek") is True:
            return dict(week, weekConflict=report(exc, fixed, hint), notice=notice)
        return dict(week, notice=f"{notice} {explain(exc)}{hint}")
    notice = ("Seçilen gün ve alışveriş listesi yenilendi. Diğer altı gün korundu." if single else
              f"{7-len(fixed)} gün yenilendi. Alışveriş listesi yeniden hesaplandı.")
    return dict(build(updated), notice=notice)
