import pytest

from app.models.patient import Patient
from app.engine.circumferences import Circumferences
from app.clinical.whtr import classify_whtr


@pytest.mark.parametrize(
    "age, kg, waist, expected",
    [
        (45, 95, 103, "increased"),
        (45, 95, 69.99, "below_range"),
        (45, 95, 70, "healthy"),
        (45, 95, 87.49, "healthy"),
        (20, 95, 87.5, "increased"),
        (45, 95, 104.99, "increased"),
        (45, 95, 105, "high"),
        (45, 95, None, "missing_waist"),
        (19, 95, 103, "age_outside_scope"),
        (45, 107.1875, 103, "bmi_outside_scope"),
        (45, 107.1874, 103, "increased"),
    ]
)
def test_whtr(age, kg, waist, expected):

    p = Patient(
        age=age,
        gender="male",
        height_cm=175,
        weight_kg=kg
    )

    m = Circumferences(
        waist_cm=waist
    )

    assert classify_whtr(p, m) == expected