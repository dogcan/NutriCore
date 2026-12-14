import pytest
from pydantic import ValidationError

from app.models.patient import Patient
from app.engine.anthropometry import calculate_bmi, classify_bmi


def test_bmi_calculation():
    patient = Patient(
        age=45,
        gender="male",
        height_cm=175,
        weight_kg=95
    )

    bmi = calculate_bmi(patient)

    assert round(bmi, 2) == 31.02


def test_negative_weight():
    with pytest.raises(ValidationError):
        Patient(
            age=45,
            gender="male",
            height_cm=175,
            weight_kg=-10
        )


def test_zero_height():
    with pytest.raises(ValidationError):
        Patient(
            age=45,
            gender="male",
            height_cm=0,
            weight_kg=85
        )


def test_invalid_age():
    with pytest.raises(ValidationError):
        Patient(
            age=150,
            gender="male",
            height_cm=175,
            weight_kg=85
        )


@pytest.mark.parametrize(
    "weight, expected",
    [
        (72, "Zayıf"),
        (74, "Normal"),
        (100, "Hafif kilolu"),
        (120, "I. derece obezite"),
        (140, "II. derece obezite"),
        (160, "III. derece obezite"),
    ]
)
def test_bmi_classification(weight, expected):
    patient = Patient(
        age=25,
        gender="male",
        height_cm=200,
        weight_kg=weight
    )

    assert classify_bmi(patient) == expected


def test_pediatric_bmi():
    patient = Patient(
        age=17,
        gender="female",
        height_cm=165,
        weight_kg=60
    )

    assert classify_bmi(patient) == (
        "Yaşa ve cinsiyete özgü değerlendirme gerekli"
    )