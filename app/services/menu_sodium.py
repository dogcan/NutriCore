"""Read-only teaching preview. No IPC endpoint, persistence or treatment output."""
from dataclasses import dataclass, replace
from fractions import Fraction

from app.clinical.menu_sodium import SodiumBudget, budget
from app.engine.menu_search import UNLIMITED, Rule
from app.services.menu_preview import Preview, preview


@dataclass(frozen=True)
class SodiumPreview:
    budget: SodiumBudget
    source: str
    menu: Preview
    totals_mg: tuple[Fraction, ...]


def simulate(request, exercise, *, day, control=UNLIMITED):
    limits = budget(exercise, client=request.client, case=request.case, day=day)
    # A second sodium constraint or ranking target would ignore the outside salt.
    if any(r.code == "na" for r in (*request.rules, *request.targets)):
        raise ValueError("Bu denemede sodyum yalnız doğrulanan günlük sınırdan alınır.")
    rule = Rule("ht:food-na", "na", "mg", limits.sign, limits.food_limit_mg)
    result = preview(replace(request, rules=(*request.rules, rule)), control=control)
    totals = []
    for candidate in result.candidates:
        # Independently check the full day against the original, unadjusted limit.
        total = candidate.amounts[-1] + Fraction(exercise.extra_salt_g.strip().replace(",", ".")) * 400
        if total > limits.upper_mg or (limits.sign == "<" and total == limits.upper_mg):
            raise ValueError("Günlük sodyum denetimi başarısız.")
        totals.append(total)
    control.check()
    return SodiumPreview(limits, exercise.source, result, tuple(totals))
