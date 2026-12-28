"""Dated visits are projections of protected case revisions."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

from app.clinical.laboratory import stamp

from app.database import clients
from app.engine.anthropometry import bmi_decimal
from app.engine.circumferences import Circumferences
from app.engine.composition import Composition, calculate
from app.engine.weight_history import Interval
from app.models.case import Case


class Visit(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    mode: Literal["new", "correct"]
    day: date
    age: int
    height_cm: float
    weight_kg: float
    fluid: Literal["clear", "edema", "ascites", "unknown"]
    measures: Circumferences = Circumferences()
    composition: dict[str, str] | None = None

    @field_validator("day", mode="before")
    @classmethod
    def check_day(cls, value):
        return value if isinstance(value, date) else stamp(value)


def visits(key, token):
    return daily_visits(clients.versions(key, token))


def daily_visits(versions):
    latest = {case.day: case for case in versions}
    if versions[-1].day != max(latest):
        raise ValueError("Son vaka sürümü en güncel görüşmeye ait değil. Tarihleri kontrol et.")
    return [latest[day] for day in sorted(latest)]


def prepare(base: Case, visit: Visit) -> Case:
    previous = base.previous
    if visit.mode == "new":
        if visit.day <= base.day:
            raise ValueError("Yeni görüşme için son görüşmeden sonraki bir tarihi seç.")
        # Intent refers to the interval ending at the old visit, not to the new interval.
        previous = tuple(Interval(previous=i.previous) for i in previous)
        previous += (Interval(previous=base.history().current),)
    elif visit.day != base.day:
        raise ValueError("Yalnız son görüşme kendi tarihinde düzeltilebilir.")
    patient = dict(gender=base.patient.gender, age=visit.age,
                   height_cm=visit.height_cm, weight_kg=visit.weight_kg)
    case = base.revise(day=visit.day, patient=patient, previous=previous,
                       clinical={**base.clinical.model_dump(), "fluid": visit.fluid},
                       measures=visit.measures, suitable=False, composition=None)
    if visit.composition is not None:
        if {"fluid", "compare"} & visit.composition.keys():
            raise ValueError("Kompozisyonun sıvı bilgisi görüşmeden alınır.")
        comp = Composition(**visit.composition, fluid=case.composition_fluid())
        case = case.revise(composition=comp)
    return case


def measurement_row(case: Case):
    p = case.patient
    values = {"weight_kg": str(p.weight_kg), "height_cm": str(p.height_cm),
              "bmi": str(bmi_decimal(p)), **case.measures.model_dump(mode="json", exclude_none=True)}
    comp = case.composition
    if comp:
        values.update({k: str(v) for k, v in calculate(p, comp).items()})
    source = next((label for field, label in (("fat_pct", "BFP"), ("fm_kg", "FM"), ("ffm_kg", "FFM"))
                   if comp and getattr(comp, field) is not None), None)
    return dict(day=case.day.isoformat(), values=values, fluid=case.clinical.fluid,
                method=comp.method if comp else None, device=comp.device if comp else None,
                source=source, suitable=case.suitable)


def handle(payload):
    key, token = payload["client"], payload["case"]
    rows = visits(key, token)
    current = rows[-1]
    if payload["action"] == "followup_list":
        comp = current.composition
        return {"rows": [measurement_row(c) for c in rows],
                "composition": comp.model_dump(mode="json", exclude_none=True,
                                               exclude={"fluid", "compare"}) if comp else None,
                "today": date.today().isoformat()}
    if payload["action"] != "followup_save" or payload.get("confirmed") is not True:
        raise ValueError("Görüşme için kayıt onayı gerekli.")
    case = prepare(current, Visit.model_validate(payload["visit"]))
    revision = clients.revise(key, token, case)
    return {"id": key, "revision": revision, "day": case.day.isoformat(), "name": case.name,
            "patient": case.patient.model_dump()}
