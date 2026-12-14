from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str = Field(pattern=r"^[a-z][a-z0-9_]+$")
    title: str = Field(min_length=1)
    author: str = Field(min_length=1)
    year: int = Field(ge=1900)
    kind: Literal["web", "guideline", "study", "consensus"]
    url: HttpUrl
    doi: str | None = None
    pmid: int | None = Field(default=None, gt=0)
    checked: date


def build_registry(rows):
    registry = {}
    for row in rows:
        source = Source.model_validate(row)
        if source.id in registry:
            raise ValueError(f"Tekrarlanan kaynak: {source.id}")
        registry[source.id] = source
    return registry


SOURCES = build_registry([
    dict(
        id="cdc_bmi",
        title="Adult BMI Categories",
        author="CDC",
        year=2024,
        kind="web",
        url="https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html",
        checked="2026-12-14",
    ),
    dict(
        id="espen_icu_2023",
        title="ESPEN practical and partially revised guideline: Clinical nutrition in the intensive care unit",
        author="Singer P et al.",
        year=2023,
        kind="guideline",
        url="https://pubmed.ncbi.nlm.nih.gov/37517372/",
        doi="10.1016/j.clnu.2023.07.011",
        pmid=37517372,
        checked="2026-12-14",
    ),
    dict(
        id="nice_ng246", title="Overweight and obesity management (NG246)",
        author="NICE", year=2025, kind="guideline",
        url="https://www.nice.org.uk/guidance/ng246/chapter/identifying-and-assessing-overweight-obesity-and-central-adiposity",
        checked="2026-12-14",
    ),
    dict(
        id="temd_2024", title="Obezite Tanı ve Tedavi Kılavuzu",
        author="TEMD", year=2024, kind="guideline",
        url="https://file.temd.org.tr/Uploads/publications/guides/documents/obezitetanitedavikilavizu-2024.pdf#page=22",
        checked="2026-12-14",
    ),
    dict(
        id="who_whr", title="Waist circumference and waist-hip ratio: report of a WHO expert consultation",
        author="WHO", year=2011, kind="web",
        url="https://www.who.int/publications/i/item/9789241501491",
        checked="2026-12-14",
    ),
    dict(
        id="glim_2025", title="GLIM consensus approach to diagnosis of malnutrition: A 5-year update",
        doi="10.1002/jpen.2756", pmid=40223699,
        author="Jensen GL et al.", year=2025, kind="consensus",
        url="https://pmc.ncbi.nlm.nih.gov/articles/PMC12053077/",
        checked="2026-12-14",
    ),
])
