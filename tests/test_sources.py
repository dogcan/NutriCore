import pytest

from pydantic import ValidationError

from app.services.sources import (
    SOURCES,
    Source,
    build_registry
)


def test_cdc():
    assert SOURCES["cdc_bmi"].doi is None


def test_espen():
    assert SOURCES["espen_icu_2023"].pmid == 37517372


def test_duplicate():
    row = SOURCES["cdc_bmi"].model_dump()

    with pytest.raises(ValueError, match="Tekrarlanan"):
        build_registry([row, row])


@pytest.mark.parametrize(
    "key, value",
    [
        ("title", "  "),
        ("url", "hatalı"),
        ("pmid", -1),
        ("kind", "blog"),
        ("checked", "2026-02-30"),
    ]
)
def test_invalid_source(key, value):
    row = SOURCES["cdc_bmi"].model_dump()

    row[key] = value

    with pytest.raises(ValidationError):
        Source.model_validate(row)