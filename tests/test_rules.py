import pytest

from pydantic import ValidationError

from app.clinical.rules import (
    RULES,
    ClinicalRule,
    build_rules,
    get_rule,
    get_rule_source
)


def test_rule_exists():
    assert "adult_bmi_classification" in RULES


def test_bmi_source():
    source = get_rule_source(
        "adult_bmi_classification"
    )

    assert source.id == "cdc_bmi"


def test_espen_source():
    source = get_rule_source(
        "icu_adjusted_weight"
    )

    assert source.pmid == 37517372


def test_missing_rule():
    with pytest.raises(KeyError):
        get_rule("unknown_rule")


def test_missing_source():
    row = RULES[
        "adult_bmi_classification"
    ].model_dump()

    row["source_id"] = "unknown_source"

    with pytest.raises(ValueError):
        build_rules([row])


def test_duplicate_rule():
    row = RULES[
        "adult_bmi_classification"
    ].model_dump()

    with pytest.raises(ValueError):
        build_rules([row, row])


def test_invalid_status():
    row = RULES[
        "adult_bmi_classification"
    ].model_dump()

    row["status"] = "invalid"

    with pytest.raises(ValidationError):
        ClinicalRule.model_validate(row)


def test_empty_population():
    row = RULES[
        "adult_bmi_classification"
    ].model_dump()

    row["population"] = ""

    with pytest.raises(ValidationError):
        ClinicalRule.model_validate(row)


def test_icu_rule_is_draft():
    rule = get_rule("icu_adjusted_weight")

    assert rule.status == "draft"


def test_reference_weight_source():
    source = get_rule_source(
        "adult_reference_weight"
    )

    assert source.author == "CDC"