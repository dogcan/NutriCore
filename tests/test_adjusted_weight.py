from decimal import Decimal

import pytest

from app.models.patient import Patient

from app.engine.adjusted_weight import (
    calculate_reference_weight,
    calculate_adjusted_weight
)


def sample_patient(age=45):
    return Patient(
        age=age,
        gender="male",
        height_cm=175,
        weight_kg=95
    )


# REFERANS AĞIRLIK TESTİ
def test_reference_weight():
    patient = sample_patient()

    result = calculate_reference_weight(
        patient=patient,
        reference_bmi=25
    )

    assert result == Decimal("76.5625")


# DÜZELTME KATSAYISI TESTLERİ
@pytest.mark.parametrize(
    "factor, expected",
    [
        (0.00, "76.5625"),
        (0.20, "80.25"),
        (0.25, "81.171875"),
        (0.33, "82.646875"),
        (0.40, "83.9375"),
        (1.00, "95")
    ]
)
def test_adjusted_weight(factor, expected):
    result = calculate_adjusted_weight(
        actual_weight=95,
        reference_weight=Decimal("76.5625"),
        factor=factor
    )

    assert result == Decimal(expected)


# GEÇERSİZ KATSAYI TESTLERİ
@pytest.mark.parametrize(
    "factor",
    [
        -0.25,
        1.25,
        float("inf"),
        float("nan")
    ]
)
def test_invalid_factor(factor):
    with pytest.raises(ValueError):
        calculate_adjusted_weight(
            actual_weight=95,
            reference_weight=Decimal("76.5625"),
            factor=factor
        )


# GEÇERSİZ BKİ TESTLERİ
@pytest.mark.parametrize(
    "bmi",
    [
        0,
        -25,
        float("inf"),
        float("nan")
    ]
)
def test_invalid_reference_bmi(bmi):
    with pytest.raises(ValueError):
        calculate_reference_weight(
            patient=sample_patient(),
            reference_bmi=bmi
        )


# PEDİATRİK HASTA KONTROLÜ
def test_pediatric_patient():
    with pytest.raises(ValueError):
        calculate_reference_weight(
            patient=sample_patient(age=17),
            reference_bmi=25
        )


# REFERANS AĞIRLIĞIN ALTINDAKİ HASTA
def test_below_reference_weight():
    with pytest.raises(ValueError):
        calculate_adjusted_weight(
            actual_weight=60,
            reference_weight=Decimal("76.5625"),
            factor=0.25
        )


# NEGATİF AĞIRLIK KONTROLÜ
def test_negative_actual_weight():
    with pytest.raises(ValueError):
        calculate_adjusted_weight(
            actual_weight=-95,
            reference_weight=Decimal("76.5625"),
            factor=0.25
        )


# EŞİT AĞIRLIK KONTROLÜ
def test_equal_weights():
    result = calculate_adjusted_weight(
        actual_weight=80,
        reference_weight=Decimal("80"),
        factor=0.25
    )

    assert result == Decimal("80")