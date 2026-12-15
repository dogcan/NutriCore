"""Convert catalog data into self-contained, as-served meal inputs."""
from dataclasses import replace
from decimal import Decimal as D

from app.database.portions import food
from app.engine.integrated import integrated
from app.engine.meal import Item, Nutrient
from app.engine.nutrient_totals import total


def food_item(db, fdc):
    fid, name = food(db, fdc)
    rows = db.execute("""SELECT n.code,n.name,n.unit,v.amount FROM nutrients n
        LEFT JOIN food_nutrients v ON n.code=v.nutrient_code AND v.food_id=?
        ORDER BY n.rowid""", (fid,))
    nutrients = tuple(Nutrient(code, label, unit, total([None if x is None else D(str(x))]))
                      for code, label, unit, x in rows)
    return Item(f"{name} • FDC {fdc}", D(100), nutrients, fdc=str(fdc))


def cooked_item(recipe, rows, source):
    # Use the finished batch amounts, never the raw or per-100-g columns.
    nutrients = tuple(Nutrient(code, name, unit, cooked)
                      for code, name, unit, _, _, cooked, _ in rows)
    return Item(f"{recipe.name} • {source}", recipe.final, nutrients, recipe.servings)


def recipe_item(db, recipe):
    recipe.validate()
    batch = replace(recipe, servings=1)
    rows = integrated(db, batch, ["0"] * len(batch.items))
    source = f"Tarif {recipe.id} v{recipe.revision} • pişirme kaybı uygulanmadı"
    return cooked_item(recipe, rows, source)
