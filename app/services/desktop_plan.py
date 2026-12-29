"""Read-only catalog queries and daily calculations for the visual editor."""
from contextlib import nullcontext
from decimal import Decimal, ROUND_FLOOR
import re
import sqlite3

from app.database import recipes, turkish, usda
from app.database.catalog import read_catalog
from app.database.meal import food_item, recipe_item
from app.engine.daily import Entry
from app.engine.meal import Line
from app.engine.targets import compare
from app.services.calculations import PlanReport


def search(db, term):
    labels = turkish.find(turkish.records_for_search(db), term)
    hits = {r["fdc"]: {"fdc": r["fdc"], "name": r["label"], "original": r["original"]}
            for r in labels[:20]}
    for fdc, name, *_ in usda.search(db, term):
        hits.setdefault(fdc, {"fdc": fdc, "name": name})
    dishes = []
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='recipes'").fetchone():
        for key, name, version in db.execute("SELECT id,name,revision FROM recipes ORDER BY name"):
            if turkish.fold(term) in turkish.fold(name):
                dishes.append({"recipe": key, "revision": version,
                               "name": f"{name} · Tarif v{version} · Pişirme kaybı uygulanmadı"})
                if len(dishes) == 10:
                    break
    return dishes + list(hits.values())[:20]


def line(db, data, saved=None):
    amount = data["grams"]
    if "snapshot" in data:
        from app.services.workspace import find
        ref = data["snapshot"]
        record = find(saved or [], ref["id"])
        i, j = ref["meal"], ref["line"]
        if type(i) is not int or type(j) is not int or min(i, j) < 0:
            raise ValueError("Geçersiz kayıtlı satır.")
        original = record.content.entries[i].lines[j]
        if ref.get("refresh"):
            from app.database.meal import refreshed_line
            original = refreshed_line(db, original)
            if original.item.recipe_revision != ref.get("recipeRevision"):
                raise ValueError("Tarif tekrar değişti. Güncel katalogla yeniden aç.")
        if amount == str(original.grams):
            return original
    if not re.fullmatch(r"[0-9]{1,6}([.,][0-9]{1,4})?", amount):
        raise ValueError("Net gramı en çok dört ondalık basamakla gir.")
    if "snapshot" in data:
        item = original.item
    elif "recipe" in data:
        recipe = recipes.load(db, data["recipe"])
        if recipe.revision != data["revision"]:
            raise ValueError("Tarif sürümü değişti. Satırı kaldırıp tarifi yeniden ekle.")
        item = recipe_item(db, recipe)
    else:
        item = food_item(db, data["fdc"])
    return Line(item, Decimal(amount.replace(",", ".")))


def nutrient_row(n):
    v = n.value
    amount = None
    if v.amount is not None:
        # Never round a partial lower bound upwards.
        amount = str(v.amount.quantize(Decimal("0.0001"), rounding=ROUND_FLOOR)
                     if v.gaps else v.amount)
    return {"code": n.code, "name": n.name, "unit": n.unit, "value": amount, "gaps": v.gaps}


def build_entries(db, meals, saved=None):
    return tuple(Entry(m["name"], m["at"], tuple(line(db, row, saved) for row in m["lines"]))
                 for m in meals)


def resolve_entries(payload, saved=None):
    meals = payload["meals"]
    rows = [r for m in meals for r in m["lines"]]
    if saved is None and any("snapshot" in r for r in rows):
        from app.services.workspace import records
        saved = records(payload["client"], payload["case"])
    live = any("snapshot" not in r or r["snapshot"].get("refresh") for r in rows)
    with (read_catalog() if live else nullcontext()) as db:
        if db:
            db.execute("BEGIN")
        return build_entries(db, meals, saved)


def report(db, meals, scenario=None, *, module=None):
    return render(build_entries(db, meals), scenario, module=module)


def target_decimal(value):
    """Drop fractional padding without rounding the stored Decimal."""
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def target_rows(day, targets):
    comparisons = compare(day, targets) if targets else ()
    return [dict(code=c.target.code, unit=c.target.unit,
                 low=target_decimal(c.target.low), high=target_decimal(c.target.high),
                 status=c.status,
                 difference=None if c.difference is None else target_decimal(c.difference),
                 percent=None if c.percent is None else str(c.percent))
            for c in comparisons]


def render(entries, scenario=None, *, module=None, targets=()):
    day = PlanReport(entries).day
    if module == "optimize":
        from app.services.optimization_view import preview
        return preview(entries, scenario)[1]
    if module == "sports":
        from app.services.sports_view import result
        return result(entries, day, scenario)
    if module == "review":
        from app.services.profile_view import result
        return result(entries, day, scenario)
    if module == "diabetes":
        from app.services.diabetes_view import diabetes_result
        return diabetes_result(entries, day, scenario)
    if scenario is not None:
        from app.services.kidney_view import kidney_result
        return kidney_result(day, scenario)
    result = {"nutrients": [nutrient_row(n) for n in day.nutrients],
            "meals": [[nutrient_row(n) for n in meal.nutrients] for meal in day.meals],
            "shares": None if day.energy_shares is None else [str(x) for x in day.energy_shares]}
    if targets:
        try:
            result["targets"] = target_rows(day, targets)
        except ValueError as exc:
            result["targetError"] = str(exc)
    return result


def plan_request(payload):
    try:
        action = payload["action"]
        if action == "search":
            with read_catalog() as db:
                db.execute("BEGIN")
                return search(db, payload["term"].strip())
        if action != "plan" and not isinstance(payload.get("scenario"), dict):
            raise ValueError("Klinik örnek için bilgi gir.")
        if action == "plan" and payload.get("targetSource"):
            from app.services.workspace import find, records
            saved = records(payload["client"], payload["case"])
            source = find(saved, payload["targetSource"])
            if source.content.kind == "draft" and not source.content.entries and source.content.source_id:
                source = find(saved, source.content.source_id, ("plan", "meal"))
            return render(resolve_entries(payload, saved), targets=source.content.targets)
        entries = resolve_entries(payload)
        return render(entries) if action == "plan" else render(entries, payload["scenario"], module=action)
    except ValueError as exc:
        return {"error": str(exc)}
    except (IndexError, KeyError, AttributeError, ArithmeticError, TypeError, sqlite3.Error, OSError):
        return {"error": "Katalog ve öğün bilgilerini kontrol et."}
