"""Catalog choices for the gram-based desktop editor, resolved in its read transaction."""
from decimal import Decimal
from fractions import Fraction

from app.database import portions, recipes
from app.engine.menu_search import MAX_TRIALS
from app.engine.optimization import parse
from app.services.desktop_plan import search, target_decimal
from app.services.menu_builder import Food, RecipeGrams


def _measures(db, fdc):
    fid, _ = portions.food(db, fdc)
    return [dict(label=label, grams=target_decimal(Decimal(str(grams))), provider=provider, release=release)
            for label, grams, provider, release in db.execute("""
                SELECT p.label, p.grams, s.provider, s.release FROM portions p
                JOIN sources s ON s.id=p.source_id WHERE p.food_id=? ORDER BY p.rowid
            """, (fid,))]


def search_choices(db, term):
    """Show ingredient identities and the actual batch yield before review."""
    rows = search(db, term.strip())
    for row in rows:
        if "recipe" not in row:
            row["measures"] = _measures(db, row["fdc"])
            continue
        recipe = recipes.load(db, row["recipe"])
        row.update(final=target_decimal(recipe.final), servings=recipe.servings,
                   ingredients=[dict(fdc=fdc, name=name, grams=grams)
                                for fdc, name, grams in db.execute("""
                                    SELECT f.external_id,f.name,i.net_g FROM recipe_items i
                                    JOIN foods f ON f.id=i.food_id WHERE i.recipe_id=? ORDER BY i.pos
                                """, (recipe.id,))])
    return rows


def _quantities(choice, remaining):
    low = parse(choice["low"])
    high = low if choice.get("high", "") == "" else parse(choice["high"])
    step = None if choice.get("step", "") == "" else parse(choice["step"])
    if high < low or (high > low and not step):
        raise ValueError("Miktar aralığı için sıralı sınırlar ve pozitif bir adım gir.")
    if high == low:
        return (low,)
    steps, remainder = divmod(high - low, step)
    if remainder:
        raise ValueError("Üst miktara tam ulaşan bir adım gir.")
    if steps + 1 > remaining:
        raise ValueError("Birleşim sınırı aşıldı. Miktar adımını büyüt.")
    return tuple(low + i * step for i in range(int(steps) + 1))


def _grams(servings, recipe):
    # Reject an unrepresentable serving before the search, not at application time.
    scaled = Fraction(servings) * Fraction(recipe.final) * 10000 / recipe.servings
    if scaled.denominator != 1:
        raise ValueError("Tarif porsiyonu dört ondalıklı grama tam çevrilemiyor. Net gram kullan.")
    return Decimal(scaled.numerator).scaleb(-4)


def component(db, defaults, additions):
    choices = list(defaults)
    notes = {}
    remaining = MAX_TRIALS - len(choices)
    for row in additions:
        if remaining < 1:
            raise ValueError("Birleşim sınırı aşıldı.")
        values = _quantities(row, remaining)
        remaining -= len(values)
        unit = row["unit"]
        if "measure" in row and unit != "measure":
            raise ValueError("Ölçü ve birim uyuşmuyor.")
        if "fdc" in row and "recipe" not in row and unit in ("g", "measure"):
            if unit == "measure":
                measure = row.get("measure")
                if measure not in _measures(db, row["fdc"]):
                    raise ValueError("Kayıtlı ölçü değişti veya bu besine ait değil. Besini yeniden seç.")
                # One multiplier applies to the whole label, including any count in its text.
                weights = []
                for n in values:
                    weight = portions.multiply(measure["grams"], n)
                    if weight != weight.quantize(Decimal("0.0001")):
                        raise ValueError("Ölçü dört ondalıklı grama tam çevrilemiyor. Net gram kullan.")
                    weights.append(weight.normalize())
                    notes[row["fdc"], weight] = dict(measure, count=target_decimal(n))
                values = tuple(weights)
            choices.append(Food(row["fdc"], values))
        elif "recipe" in row and "fdc" not in row and unit in ("g", "porsiyon"):
            key, revision = row["recipe"], row["revision"]
            if any(type(v) is not int or v < 1 for v in (key, revision)):
                raise ValueError("Tarif kimliği ve sürümü gerekli.")
            if unit == "porsiyon":
                recipe = recipes.load(db, key)
                if recipe.revision != revision:
                    raise ValueError("Tarif sürümü değişti. Seçenekleri yeniden yükle.")
                values = tuple(_grams(n, recipe) for n in values)
            choices.append(RecipeGrams(key, revision, values))
        else:
            raise ValueError("Besin, tarif ve miktar birimi uyuşmuyor.")
    return tuple(choices), notes


def food_codes(db, codes):
    if not isinstance(codes, list) or len(set(codes)) != len(codes):
        raise ValueError("Seçim listesindeki FDC kimliklerini kontrol et.")
    for code in codes:
        if not isinstance(code, str) or not code.isascii() or not code.isdigit():
            raise ValueError("Seçim için geçerli FDC kimliği gerekli.")
        portions.food(db, code)
    return frozenset(codes)
