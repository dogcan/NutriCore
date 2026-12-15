"""Conditional mass balance for a single serving with no discarded solids or broth."""
from dataclasses import dataclass
from decimal import Decimal as D
from app.database.filters import number
from app.database.recipes import Recipe
from app.engine.cooking import ingredients
from app.engine.integrated import integrated
from app.engine.nutrient_totals import Value

OILS = {"171413","171025","172336"}
MACROS = {"energy","protein","fat","carb_total","carb_available","fiber"}
WET = {"0502","0522","3456","3776"}
AMINO = {"leu","ile","val","lys","met","trp","thr","phe","his"}


@dataclass(frozen=True)
class Balance:
    rows: tuple
    oil_in: D
    oil_kept: D
    evaporation: D
    grams: tuple
    kept: tuple

    def missing_mass(self, gaps):
        missing = sum(self.grams[i - 1] for i in gaps)
        return missing, 100 * (sum(self.grams) - missing) / sum(self.grams)


def balance(db, recipe, methods, retained):
    parts = list(ingredients(db,recipe))
    oils = {i for i,(fdc,_,_) in enumerate(parts,1) if fdc in OILS}
    if set(retained) != oils:
        raise ValueError("Her desteklenen sıvı yağ için yemeğe geçen gramı belirt.")
    if any(m not in WET | {"0"} for m in methods):
        raise ValueError("Süzme, belirsiz işlem veya farklı pişirme için senaryo 2 kullan.")
    raw = list(integrated(db,recipe,methods))
    grams = tuple(g for _,g in recipe.items)
    kept = list(grams)
    items, codes = [], []
    for i,((fid,g),method) in enumerate(zip(recipe.items,methods,strict=True),1):
        if i in oils:
            kept[i-1] = number(retained[i])
            if kept[i-1] > g:
                raise ValueError("Geçen yağ, kartta kullanılan yağı aşamaz. Önce kartı güncelle.")
        if kept[i-1]:
            items.append((fid,kept[i-1]))
            codes.append(method)
    net = sum(kept,D(0))
    if net < recipe.final:
        raise ValueError("Son ağırlık kalan girdiyi aşıyor. Su ve yağ girişlerini kontrol et.")
    adjusted = Recipe(recipe.name,tuple(items),net,1)
    steam = net-recipe.final
    positions = [i for i,g in enumerate(kept,1) if g]
    def restore(value):
        return Value(value.amount,tuple(positions[i-1] for i in value.gaps),len(positions))
    rows = []
    for old,new in zip(raw,integrated(db,adjusted,codes),strict=True):
        key = old[0]
        if key=="water":
            water = new[3]
            if water.gaps:
                raise ValueError("Eksik su verisiyle kütle dengesi doğrulanamadı. Senaryo 2 kullan.")
            if water.amount < steam:
                raise ValueError("Kayıp, girdideki sudan fazla. Süzme veya diğer kayıpları kontrol et.")
            value = Value(water.amount-steam,(),len(positions))
        elif key in MACROS:
            value = restore(new[3])
        else:
            value = restore(new[5])
        rows.append((*old[:5],value,value.per100(recipe.final)))
    return Balance(tuple(rows),sum((grams[i-1] for i in oils),D(0)),
                   sum((kept[i-1] for i in oils),D(0)),steam,grams,tuple(kept))
