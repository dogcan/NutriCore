"""Preconditions for a fictional, single-profile sodium exercise only."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.clinical.plan_profiles import PROFILES, inputs
from app.engine.minerals import sodium_equivalent


@dataclass(frozen=True)
class SodiumExercise:
    client: str
    case: str
    day: date
    age: int
    scope: bool
    eligible: bool
    matched: bool
    exclusions_reviewed: bool
    standard_salt: bool
    outside_only: bool
    extra_salt_g: str
    upper_mg: str
    sign: str
    source: str
    approved: bool


@dataclass(frozen=True)
class SodiumBudget:
    upper_mg: Decimal
    outside_mg: Decimal
    food_limit_mg: Decimal
    sign: str


def budget(exercise, *, client, case, day):
    if (type(day) is not date or type(exercise.day) is not date
            or (exercise.client, exercise.case, exercise.day) != (client, case, day)):
        raise ValueError("Sınır açık danışana, vaka sürümüne ve plan gününe ait olmalı.")
    if type(exercise.age) is not int or exercise.exclusions_reviewed is not True:
        raise ValueError("Yaş ve kapsam dışı durumlar doğrulanmalı.")
    if (exercise.standard_salt is not True or exercise.outside_only is not True
            or not isinstance(exercise.extra_salt_g, str) or not exercise.extra_salt_g.strip()):
        raise ValueError("Yalnız plan dışında kalan standart tuz miktarını doğrula.")
    source = exercise.source.strip() if isinstance(exercise.source, str) else ""
    if not 1 <= len(source) <= 160 or not source.isprintable():
        raise ValueError("Sodyum sınırının kaynağını 1–160 yazdırılabilir karakterle belirt.")
    if (exercise.approved is not True or exercise.sign not in ("<", "<=")
            or not isinstance(exercise.upper_mg, str) or not exercise.upper_mg.strip()):
        raise ValueError("Kaynak, onay, karşılaştırma işareti ve kişisel sodyum sınırı gerekli.")
    _, fields = inputs(dict(profile="ht", age=exercise.age, scope=exercise.scope,
                            eligible=exercise.eligible, matched=exercise.matched,
                            salt=exercise.extra_salt_g, limit=exercise.upper_mg), PROFILES)
    extra = sodium_equivalent(fields["salt"])
    remaining = fields["limit"] - extra
    if remaining < 0 or (remaining == 0 and exercise.sign == "<"):
        raise ValueError("Plan dışı tuz tek başına sodyum sınırını karşılamıyor.")
    return SodiumBudget(fields["limit"], extra, remaining, exercise.sign)
