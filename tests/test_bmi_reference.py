"""Independent rational arithmetic checks against the CDC 20+ table, 2024-03-19."""
from fractions import Fraction

import pytest

from app.engine.anthropometry import classify_bmi
from app.engine.weight_reference import adult_weight_range
from app.models.patient import Patient
from app.services.desktop import respond


@pytest.mark.parametrize("height", [160, 176, 200])
@pytest.mark.parametrize("boundary,below,above", [
    ("18.5", "Zayıf", "Normal"),
    ("25", "Normal", "Hafif kilolu"),
    ("30", "Hafif kilolu", "I. derece obezite"),
    ("35", "I. derece obezite", "II. derece obezite"),
    ("40", "II. derece obezite", "III. derece obezite"),
])
def test_cdc_threshold_before_display_rounding(height, boundary, below, above):
    square = Fraction(height, 100) ** 2
    for offset in (-1, 0, 1):
        weight = Fraction(boundary) * square + Fraction(offset, 10000)
        kg = str(float(weight))
        assert Fraction(kg) == weight
        patient = dict(age=20, gender="female", height_cm=height, weight_kg=kg)
        data = respond(dict(action="summary", form=dict(name="Trial", patient=patient)))
        assert data["category"] == (below if offset < 0 else above)
        assert data["within"] == (Fraction(37, 2) * square <= weight < 25 * square)
        assert Fraction(data["low"]) == Fraction(37, 2) * square
        assert Fraction(data["high"]) == 25 * square
        assert abs(Fraction(data["bmi"]) - weight / square) < Fraction(1, 10**24)


def test_age_19_does_not_use_adult_table():
    patient = Patient(age=19, gender="male", height_cm=200, weight_kg=100)
    assert adult_weight_range(patient) is None
    assert classify_bmi(patient) == "Yaşa ve cinsiyete özgü değerlendirme gerekli"
