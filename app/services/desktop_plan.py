"""Read-only catalog queries and daily calculations for the visual editor."""
from decimal import Decimal, ROUND_FLOOR
import re
import sqlite3

from app.database import recipes, turkish, usda
from app.database.catalog import read_catalog
from app.database.meal import food_item, recipe_item
from app.engine.daily import Entry
from app.engine.meal import Line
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


def line(db, data):
    amount = data["grams"]
    if not re.fullmatch(r"[0-9]{1,6}([.,][0-9]{1,4})?", amount):
        raise ValueError("Net gramı en çok dört ondalık basamakla gir.")
    if "recipe" in data:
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


def report(db, meals, scenario=None, *, module=None):
    entries = tuple(Entry(m["name"], m["at"], tuple(line(db, row) for row in m["lines"]))
                    for m in meals)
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
    return {"nutrients": [nutrient_row(n) for n in day.nutrients],
            "meals": [[nutrient_row(n) for n in meal.nutrients] for meal in day.meals],
            "shares": None if day.energy_shares is None else [str(x) for x in day.energy_shares]}


def plan_request(payload):
    try:
        with read_catalog() as db:
            db.execute("BEGIN")
            if payload["action"] == "search":
                return search(db, payload["term"].strip())
            if payload["action"] in ("kidney", "diabetes", "review", "sports", "optimize"):
                if not isinstance(payload.get("scenario"), dict):
                    raise ValueError("Klinik örnek için bilgi gir.")
                return report(db, payload["meals"], payload["scenario"], module=payload["action"])
            return report(db, payload["meals"])
    except ValueError as exc:
        return {"error": str(exc)}
    except (KeyError, AttributeError, ArithmeticError, TypeError, sqlite3.Error, OSError):
        return {"error": "Katalog ve öğün bilgilerini kontrol et."}
