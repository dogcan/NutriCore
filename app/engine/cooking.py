"""USDA Release 6 subset. Percent retained applies to ingredient amounts once."""
from decimal import Decimal as D

CODES = "ca fe mg p k na zn vit_c b1 b2 b3 b6 folate".split()
FACTORS = {}
FACTORS["3451"] = dict(zip(CODES, [100, 100, 100, 100, 100, 100, 100, 75, 90, 95, 95, 95, 80], strict=True))
FACTORS["3454"] = dict(zip(CODES, [95, 95, 95, 90, 90, 95, 95, 70, 85, 95, 95, 95, 70], strict=True))
FACTORS["3455"] = dict(zip(CODES, [95, 95, 95, 90, 90, 95, 95, 65, 80, 90, 90, 90, 65], strict=True))
FACTORS["3456"] = dict(zip(CODES, [100, 100, 100, 100, 100, 100, 100, 75, 90, 95, 95, 95, 80], strict=True))
FACTORS["3460"] = dict(zip(CODES, [100, 100, 100, 100, 100, 100, 100, 75, 85, 95, 95, 95, 70], strict=True))
FACTORS["3464"] = dict(zip(CODES, [100, 100, 100, 100, 100, 100, 100, 75, 90, 95, 95, 95, 80], strict=True))
FACTORS["3465"] = dict(zip(CODES, [100, 100, 100, 100, 100, 100, 100, 80, 90, 95, 95, 95, 80], strict=True))
FACTORS["3771"] = dict(zip(CODES, [100, 100, 100, 100, 100, 100, 100, 85, 90, 95, 95, 95, 85], strict=True))
FACTORS["3774"] = dict(zip(CODES, [95, 95, 95, 90, 90, 95, 95, 80, 85, 95, 90, 90, 70], strict=True))
FACTORS["3775"] = dict(zip(CODES, [95, 95, 95, 90, 90, 95, 95, 75, 80, 90, 85, 85, 65], strict=True))
FACTORS["3776"] = dict(zip(CODES, [100, 100, 100, 100, 100, 100, 100, 85, 90, 95, 95, 90, 85], strict=True))
FACTORS["3780"] = dict(zip(CODES, [100, 100, 100, 100, 100, 100, 100, 85, 85, 95, 90, 90, 70], strict=True))
FACTORS["3784"] = dict(zip(CODES, [100, 100, 100, 100, 100, 100, 100, 85, 90, 95, 95, 90, 85], strict=True))
FACTORS["0501"] = dict(zip(CODES, [85, 85, 80, 90, 75, 90, 85, 65, 65, 75, 70, 70, 60], strict=True))
FACTORS["0502"] = dict(zip(CODES, [90, 90, 85, 95, 80, 95, 90, 70, 70, 80, 75, 75, 65], strict=True))
FACTORS["0521"] = dict(zip(CODES, [85, 80, 75, 85, 70, 90, 85, 65, 60, 70, 65, 65, 45], strict=True))
FACTORS["0522"] = dict(zip(CODES, [90, 85, 80, 90, 75, 95, 90, 70, 65, 75, 70, 70, 50], strict=True))

# Food group assignments are educational approximations, not USDA FDC crosswalks.
GROUPS = {"172420": "05", "170393": "34", "170000": "37"}
METHODS = {
    "0501": "15–20 dk haşlama, süzülmüş", "0502": "15–20 dk haşlama, suyu kullanılmış",
    "0521": "45–75 dk haşlama, süzülmüş", "0522": "45–75 dk haşlama, suyu kullanılmış",
    "3451": "Fırın", "3454": "Az suda haşlama, süzülmüş",
    "3455": "Üzerini örten suda haşlama, süzülmüş", "3456": "Haşlama, suyu kullanılmış",
    "3460": "Sote", "3464": "Buhar", "3465": "Yüksek ateşte karıştırarak kızartma",
    "3771": "Fırın", "3774": "Az suda haşlama, süzülmüş",
    "3775": "Üzerini örten suda haşlama, süzülmüş", "3776": "Haşlama, suyu kullanılmış",
    "3780": "Kızartma", "3784": "Buhar",
}


def options(fdc):
    return [k for k in METHODS if k[:2] == GROUPS.get(fdc)]


def ingredients(db, recipe):
    recipe.validate()
    for fid, grams in recipe.items:
        row = db.execute("SELECT external_id,name FROM foods WHERE id=?", (fid,)).fetchone()
        if not row:
            raise ValueError("Malzeme bulunamadı.")
        yield str(row[0]), row[1], grams


def compare(db, recipe, choices):
    """0 means unchanged by explicit assumption. ? means unknown treatment."""
    totals = {key: [D(0), D(0), [], []] for key in CODES}
    if len(choices) != len(recipe.items):
        raise ValueError("Her malzeme için bir işlem seç.")
    for pos, ((fdc, _, grams), (fid, _), method) in enumerate(
            zip(ingredients(db, recipe), recipe.items, choices, strict=True), 1):
        if method not in ["0", "?", *options(fdc)]:
            raise ValueError("Bu besin için geçersiz işlem.")
        values = dict(db.execute("SELECT nutrient_code,amount FROM food_nutrients WHERE food_id=?", (fid,)))
        for code, result in totals.items():
            if values.get(code) is None:
                result[2].append(pos)
                continue
            amount = D(str(values[code])) * grams / 100
            result[0] += amount
            if method == "?":
                result[3].append(pos)
            else:
                percent = 100 if method == "0" else FACTORS[method][code]
                result[1] += amount * percent / 100
    for code, (before, after, missing, unknown) in totals.items():
        yield (code, None if missing else before,
               None if missing or unknown else (after, after * 100 / recipe.final, after / recipe.servings),
               missing, unknown)
