"""One serving per recipe. Summary coverage counts rows, not grams."""
from dataclasses import dataclass
from decimal import Decimal as D
from app.database.filters import number
from app.database.portions import food
from app.database.recipes import Recipe
from app.engine.cooking import FACTORS, ingredients, options


@dataclass(frozen=True)
class Value:
    amount: D | None
    gaps: tuple
    size: int

    @property
    def coverage(self):
        return D(100) * (self.size - len(self.gaps)) / self.size

    def per100(self, grams):
        return Value(None if self.amount is None else self.amount * 100 / grams,
                     self.gaps, self.size)


def prepare(db, base, extra_water, final):
    base.validate()
    if base.servings != 1 or base.raw != base.final:
        raise ValueError("Tek kişilik girdi profili gerekli.")
    items = base.items
    water = number(extra_water)
    if water:
        fid, _ = food(db, "174158")
        if any(f == fid for f,_ in items):
            raise ValueError("Bu su zaten profilde. Ek suyu 0 gir veya kartı düzelt.")
        items += ((fid,water),)
    recipe = Recipe(base.name,items,number(final),1)
    recipe.validate()
    return recipe


def total(values):
    gaps = tuple(i for i,v in enumerate(values,1) if v is None)
    known = [v for v in values if v is not None]
    return Value(sum(known,D(0)) if known else None, gaps, len(values))


def integrated(db, recipe, methods):
    if recipe.servings != 1 or len(methods) != len(recipe.items):
        raise ValueError("Tek porsiyon ve her satır için işlem gerekli.")
    data = []
    for (fdc,_,g), (fid,_), method in zip(ingredients(db,recipe),recipe.items,methods,strict=True):
        if method not in ("?", "0", *options(fdc)):
            raise ValueError("Geçersiz pişirme işlemi.")
        row = dict(db.execute("SELECT nutrient_code,amount FROM food_nutrients WHERE food_id=?", (fid,)))
        data.append((g,method,row))
    for code,name,unit in db.execute("SELECT code,name,unit FROM nutrients ORDER BY rowid"):
        before, after = [], []
        for grams,method,row in data:
            x = row.get(code)
            amount = None if x is None else D(str(x))*grams/100
            if amount is not None and (not amount.is_finite() or amount < 0):
                raise ValueError("Geçersiz besin verisi.")
            before.append(amount)
            pct = 100 if method == "0" else FACTORS.get(method,{}).get(code)
            after.append(None if amount is None or pct is None else amount*pct/100)
        # Do not infer water from mass loss, or show a spurious partial
        # cooked macro when USDA has no coefficients for the entire nutrient.
        if (code=="water" and recipe.final != recipe.raw) or (
                any(m in FACTORS for m in methods) and not any(code in f for f in FACTORS.values())):
            after = [None]*len(before)
        raw, cooked = total(before), total(after)
        yield code,name,unit,raw,raw.per100(recipe.raw),cooked,cooked.per100(recipe.final)
