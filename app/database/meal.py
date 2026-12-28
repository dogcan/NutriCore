"""Convert catalog data into self-contained, as-served meal inputs."""
from dataclasses import replace
from decimal import Decimal as D

from app.database.portions import food
from app.engine.integrated import integrated
from app.engine.meal import Item, Nutrient
from app.engine.nutrient_totals import total


def origin(db, fid):
    return db.execute("""SELECT f.external_id, s.provider || ' ' || s.release || ' • ' || f.preparation
                         FROM foods f JOIN sources s ON s.id=f.source_id WHERE f.id=?""", (fid,)).fetchone()


def food_item(db, fdc):
    fid, name = food(db, fdc)
    rows = db.execute("""SELECT n.code,n.name,n.unit,v.amount FROM nutrients n
        LEFT JOIN food_nutrients v ON n.code=v.nutrient_code AND v.food_id=?
        ORDER BY n.rowid""", (fid,))
    nutrients = tuple(Nutrient(code, label, unit, total([None if x is None else D(str(x))]))
                      for code, label, unit, x in rows)
    return Item(f"{name} • FDC {fdc}", D(100), nutrients, fdc=str(fdc), source=origin(db, fid)[1])


def cooked_item(recipe, rows, source, db=None):
    # Use the finished batch amounts, never the raw or per-100-g columns.
    nutrients = tuple(Nutrient(code, name, unit, cooked)
                      for code, name, unit, _, _, cooked, _ in rows)
    ingredients = tuple((*origin(db, fid), grams) for fid, grams in recipe.items) if db else ()
    return Item(f"{recipe.name} • {source}", recipe.final, nutrients, recipe.servings,
                source=source, recipe_id=recipe.id, recipe_revision=recipe.revision,
                ingredients=ingredients)


def refreshed_line(db, line):
    from app.database.recipes import load
    item = line.item
    if item.fdc:
        fresh = food_item(db, item.fdc)
    elif item.recipe_id and item.source.startswith("Tarif "):
        fresh = recipe_item(db, load(db, item.recipe_id))
    else:
        raise ValueError("Pişirme senaryosunu Menü 33 ile yeniden doğrula.")
    return replace(line, item=fresh)


def recipe_item(db, recipe):
    recipe.validate()
    batch = replace(recipe, servings=1)
    rows = integrated(db, batch, ["0"] * len(batch.items))
    source = f"Tarif {recipe.id} v{recipe.revision} • pişirme kaybı uygulanmadı"
    return cooked_item(recipe, rows, source, db)
