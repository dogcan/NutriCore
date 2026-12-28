"""Validated, self-contained records for the fictional client workspace."""
from datetime import date, datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.clinical.laboratory import evaluate
from app.engine.daily import Entry, analyze_day
from app.engine.targets import Target, compare
from app.models.case import Case


def identifier():
    return uuid4().hex


class Stored(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class Plan(Stored):
    kind: Literal["plan", "draft", "meal"] = "plan"
    day: date
    title: str = Field(min_length=1, max_length=100)
    note: str = Field(default="", max_length=500)
    entries: tuple[Entry, ...]
    targets: tuple[Target, ...] = ()
    source_id: str | None = None

    @model_validator(mode="after")
    def check(self):
        if not self.title.strip() or not self.title.isprintable() or not self.note.isprintable():
            raise ValueError("Plan başlığı veya açıklaması geçersiz.")
        if self.kind == "meal" and len(self.entries) != 1:
            raise ValueError("Tek bir öğün seç.")
        day = analyze_day(self.entries)
        if self.targets:
            compare(day, self.targets)
        return self


class Measurement(Stored):
    kind: Literal["lab"] = "lab"
    data: dict[str, str | bool]
    prior_id: str | None = None

    @model_validator(mode="after")
    def check(self):
        evaluate(self.data)
        return self


class Record(Stored):
    id: str = Field(default_factory=identifier)
    series: str = Field(default_factory=identifier)
    revision: int = Field(default=1, ge=1)
    case_id: str
    created: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    content: Plan | Measurement = Field(discriminator="kind")


class Archive(Stored):
    cases: list[Case] = Field(min_length=1)
    tokens: list[str]
    records: list[Record]

    @model_validator(mode="after")
    def check(self):
        if (len(set(self.tokens)) != len(self.cases) or len(self.tokens) != len(self.cases)
                or any(row.case_id not in self.tokens for row in self.records)):
            raise ValueError("Yedekteki vaka sürümleri uyumsuz.")
        return self
