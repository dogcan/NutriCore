import pytest

from pydantic import ValidationError

from app.engine.circumferences import (
    Circumferences,
    ratios
)

from app.models.patient import Patient


patient = Patient(
    age=45,
    gender="male",
    height_cm=175,
    weight_kg=95
)


def test_ratios():

    m = Circumferences(
        waist_cm=103,
        hip_cm=107
    )

    whr, whtr = ratios(patient, m)

    assert f"{whr:.3f}" == "0.963"
    assert f"{whtr:.3f}" == "0.589"


def test_no_waist():

    assert ratios(
        patient,
        Circumferences()
    ) == (None, None)


def test_no_hip():

    m = Circumferences(
        waist_cm=87.5
    )

    assert ratios(patient, m) == (None, 0.5)


@pytest.mark.parametrize(
    "value",
    [
        0,
        -1,
        "NaN",
        "Infinity"
    ]
)
def test_invalid_waist(value):

    with pytest.raises(ValidationError):
        Circumferences(waist_cm=value)