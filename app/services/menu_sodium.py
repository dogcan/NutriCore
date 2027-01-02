"""Shared checks for the fictional exercise and the daily desktop preview."""
from dataclasses import dataclass, replace
from fractions import Fraction

from app.clinical.menu_sodium import SodiumBudget, SodiumExercise, budget
from app.engine.menu_search import UNLIMITED, Rule
from app.services.menu_preview import Preview, preview


@dataclass(frozen=True)
class SodiumCheck:
    exercise: SodiumExercise
    budget: SodiumBudget

    @property
    def rule(self):
        return Rule("ht:food-na", "na", "mg", self.budget.sign, self.budget.food_limit_mg)

    def total(self, food_mg):
        # Recompute from the original declaration, independently of the search limit.
        total = food_mg + Fraction(self.exercise.extra_salt_g.strip().replace(",", ".")) * 400
        if total > self.budget.upper_mg or (self.budget.sign == "<" and total == self.budget.upper_mg):
            raise ValueError("Günlük sodyum denetimi başarısız.")
        return total


def prepare(exercise, *, client, case, day):
    limits = budget(exercise, client=client, case=case, day=day)
    return SodiumCheck(replace(exercise, source=exercise.source.strip()), limits)


@dataclass(frozen=True)
class SodiumPreview:
    budget: SodiumBudget
    source: str
    menu: Preview
    totals_mg: tuple[Fraction, ...]


def simulate(request, exercise, *, day, control=UNLIMITED):
    check = prepare(exercise, client=request.client, case=request.case, day=day)
    # A second sodium constraint or ranking target would ignore the outside salt.
    if any(r.code == "na" for r in (*request.rules, *request.targets)):
        raise ValueError("Bu denemede sodyum yalnız doğrulanan günlük sınırdan alınır.")
    result = preview(replace(request, rules=(*request.rules, check.rule)), control=control)
    totals = tuple(check.total(candidate.amounts[-1]) for candidate in result.candidates)
    control.check()
    return SodiumPreview(check.budget, check.exercise.source, result, totals)
