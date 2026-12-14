from decimal import Decimal
import pytest

from app.models.patient import Patient
from app.engine.weight_reference import (
    adult_weight_range,
    reference_text
)


def sample(age=45, gender="male", kg=95):
    return Patient(
        age=age,
        gender=gender,
        height_cm=175,
        weight_kg=kg
    )


@pytest.mark.parametrize("age", [17, 19])
def test_under_20(age):
    assert adult_weight_range(sample(age)) is None


@pytest.mark.parametrize(
    "age, gender",
    [
        (20, "female"),
        (45, "male"),
        (65, "female")
    ]
)
def test_bounds(age, gender):
    limits = adult_weight_range(sample(age, gender))

    assert limits.minimum_kg == Decimal("56.65625")
    assert limits.upper_exclusive_kg == Decimal("76.5625")


@pytest.mark.parametrize(
    "kg, expected",
    [
        (56.65624, False),
        (56.65625, True),
        (72, True),
        (76.56249, True),
        (76.5625, False),
        (95, False)
    ]
)
def test_membership(kg, expected):
    limits = adult_weight_range(sample(kg=kg))

    assert limits.contains(kg) is expected


def test_no_automatic_goal():
    assert "hedefi belirlenmedi" in reference_text(sample())