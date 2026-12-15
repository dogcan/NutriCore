"""Read a recipe in batches, retaining duplicate lines and input order."""
from itertools import batched


def ingredient_rows(db, recipe, *, nutrients=True):
    recipe.validate()
    for batch in batched(recipe.items, 500):
        ids = tuple(dict.fromkeys(fid for fid, _ in batch))
        placeholders = ",".join("?" for _ in ids)
        query = f"SELECT id, external_id, name FROM foods WHERE id IN ({placeholders})"
        foods = {fid: (str(key), name, {}) for fid, key, name in db.execute(query, ids)}
        if len(foods) != len(ids):
            raise ValueError("Malzeme bulunamadı.")
        if nutrients:
            query = f"""SELECT food_id, nutrient_code, amount FROM food_nutrients
                        WHERE food_id IN ({placeholders})"""
            for fid, code, amount in db.execute(query, ids):
                foods[fid][2][code] = amount
        for fid, grams in batch:
            key, name, values = foods[fid]
            yield key, name, grams, values
