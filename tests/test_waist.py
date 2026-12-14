import pytest

from app.models.patient import Patient
from app.engine.circumferences import Circumferences
from app.clinical.waist import compare_waist


@pytest.mark.parametrize(
    "age, gender, waist, hip, wc, whr",
    [
        (
            45, "male", 100, 110,
            "at_or_above", "at_or_above"
        ),
        (
            45, "male", 90, 100,
            "below", "at_or_above"
        ),
        (
            45, "male", 89.99, 100,
            "below", "below"
        ),
        (
            45, "female", 90, 110,
            "at_or_above", "below"
        ),
        (
            45, "female", 85, 100,
            "below", "at_or_above"
        ),
        (
            45, "female", 84.99, 100,
            "below", "below"
        ),
        (
            20, "male", 103, None,
            "at_or_above", "missing_hip"
        ),
        (
            45, "male", None, 107,
            "missing_waist", "missing_waist"
        ),
        (
            19, "male", 103, 107,
            "age_outside_scope", "age_outside_scope"
        ),
        (
            45, "x", 103, 107,
            "unknown_sex", "unknown_sex"
        ),
    ]
)
def test_waist(age, gender, waist, hip, wc, whr):

    p = Patient(
        age=age,
        gender=gender,
        height_cm=175,
        weight_kg=95
    )

    m = Circumferences(
        waist_cm=waist,
        hip_cm=hip
    )

    assert compare_waist(p, m) == (wc, whr)