"""Recompute the active case scenario with the same safeguards as Menu 21."""
from app.clinical.assessment import compute
from app.engine.targets import Target


def case_targets(case, pref, *, stress):
    if case is None or pref is None:
        raise ValueError("Önce aktif vaka için Menü 21 tercihlerini onayla.")
    _, goal, rows, protein = compute(case, pref, stress=stress)
    energy = Target("energy", "kcal", goal.energy, goal.energy)
    targets = [energy]
    for code, (_, grams, _, _) in zip(("carb_total", "protein", "fat"), rows, strict=True):
        if code == "protein" and protein is not None:
            if protein.overlap is None or not protein.overlap[0] <= grams <= protein.overlap[1]:
                raise ValueError("Protein hedefleri çelişiyor. Menü 21 tercihlerini yeniden değerlendir.")
        targets.append(Target(code, "g", grams, grams))
    return tuple(targets)
