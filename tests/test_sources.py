from pathlib import Path
from zipfile import ZipFile

import pytest

from pydantic import ValidationError

from app.database import usda
from app.references import reference_url
from app.services.menu_daily import UNITS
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


def test_menu_inventory_cites_the_registered_editions():
    inventory = (Path(__file__).resolve().parents[1] / "docs" / "menu-rules.md").read_text(encoding="utf-8")
    for key in ("who_sodium_guideline", "who_sodium", "ada27_nutrition", "cdc_carb_count",
                "usda_foundation", "usda_sr"):
        assert f"[{key}]({reference_url(key)})" in inventory
    assert SOURCES["who_sodium_guideline"].year == 2012


def test_menu_nutrients_match_sr_legacy_ids_and_units():
    expected = {
        "1003": ("203", "protein", "g"), "1004": ("204", "fat", "g"),
        "1005": ("205", "carb_total", "g"), "1008": ("208", "energy", "kcal"),
        "1079": ("291", "fiber", "g"), "1093": ("307", "na", "mg"),
    }
    assert usda.SOURCE == ("USDA FoodData Central - SR Legacy", "2018-04")
    with ZipFile(usda.ARCHIVE) as archive:
        rows = {r["id"]: r for r in usda.rows(archive, "nutrient")}
    for key, (number, code, unit) in expected.items():
        assert usda.CODES[key] == code
        assert (rows[key]["nutrient_nbr"], rows[key]["unit_name"].lower()) == (number, unit)
    assert UNITS == {code: unit for _, code, unit in expected.values() if code not in ("na", "fiber")}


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
