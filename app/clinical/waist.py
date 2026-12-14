from decimal import Decimal as D


# TEMD 2024 Tablo 2
# WHO 2011 Ek A, Tablo A1

LIMITS = {
    "male": (D("100"), D("0.90")),
    "female": (D("90"), D("0.85")),
}


def compare_waist(patient, m):

    if patient.age < 20:
        return "age_outside_scope", "age_outside_scope"

    if patient.gender not in LIMITS:
        return "unknown_sex", "unknown_sex"

    if m.waist_cm is None:
        return "missing_waist", "missing_waist"

    waist_limit, whr_limit = LIMITS[patient.gender]

    waist = (
        "at_or_above"
        if m.waist_cm >= waist_limit
        else "below"
    )

    if m.hip_cm is None:
        return waist, "missing_hip"

    reached = m.waist_cm >= whr_limit * m.hip_cm

    return (
        waist,
        "at_or_above" if reached else "below"
    )