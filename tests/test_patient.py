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

def test_nested_patient_requires_validated_correction():
    from app.services.case_view import example
    case = example()
    with pytest.raises(ValidationError):
        case.patient.weight_kg = -1
    with pytest.raises(ValidationError):
        case.correct(weight_kg=-1)
    assert case.patient.weight_kg == 95
    assert case.correct(weight_kg=90).patient.weight_kg == 90


@pytest.mark.parametrize("field", ["height_cm", "weight_kg"])
def test_infinite_measurements(field):
    data = dict(age=45, gender="male", height_cm=175, weight_kg=95)
    data[field] = float("inf")
    with pytest.raises(ValidationError):
        Patient(**data)


@pytest.mark.parametrize("weight, expected", [
    (47.36, "Normal"),
    (63.9999, "Normal"),
    (64, "Hafif kilolu"),
    (76.8, "I. derece obezite"),
    (89.6, "II. derece obezite"),
    (102.4, "III. derece obezite"),
])
def test_exact_bmi_boundaries(weight, expected):
    patient = Patient(age=30, gender="female", height_cm=160, weight_kg=weight)
    assert classify_bmi(patient) == expected
