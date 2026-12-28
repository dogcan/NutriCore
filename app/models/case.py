"""Tek bir kurgusal görüşme. Güncel kilo yalnızca Patient içinde tutulur."""
from dataclasses import dataclass, field
from datetime import date
from uuid import uuid4
from typing import TYPE_CHECKING, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.models.patient import Patient
from app.engine.weight_history import Weight, History, Interval
from app.engine.circumferences import Circumferences
from app.engine.composition import Composition, calculate


if TYPE_CHECKING:
    from app.models.workspace import Record


class Note(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class Nutrition(Note):
    meals: str = ""
    skipped: str = ""
    likes: str = ""
    dislikes: str = ""
    excluded: str = ""
    allergies: str = ""
    intolerance: str = ""
    budget: str = ""
    kitchen: str = ""
    water: str = ""
    goal: str = ""


class Clinical(Note):
    diagnoses: str = ""
    operations: str = ""
    drugs: str = ""
    symptoms: str = ""
    appetite: str = ""
    swallowing: str = ""
    activity: str = ""
    sleep: str = ""
    occupation: str = ""
    fluid: Literal["clear", "edema", "ascites", "unknown"] = "unknown"


class Case(Note):
    name: str = Field(min_length=1, max_length=60)
    day: date = Field(default_factory=date.today)
    patient: Patient
    clinical: Clinical = Clinical()
    nutrition: Nutrition = Nutrition()
    measures: Circumferences = Circumferences()
    suitable: bool = False
    previous: tuple[Interval, ...] = ()
    composition: Composition | None = None

    def history(self):
        current = Weight(day=self.day, kg=self.patient.weight_kg, fluid=self.clinical.fluid)
        return History(age=self.patient.age, current=current, previous=self.previous)

    @model_validator(mode="after")
    def check(self):
        p = self.patient
        if not (20 <= p.age <= 120 and 0 < p.height_cm <= 300 and 0 < p.weight_kg <= 1000):
            raise ValueError("Eğitim profili 20–120 yaş, boy cm (en çok 300), ağırlık kg (en çok 1000).")
        if p.gender not in ("male", "female", "unknown"):
            raise ValueError("Referans için male, female veya unknown gir.")
        if not (1900 <= self.day.year and self.day <= date.today()):
            raise ValueError("Geçerli bir görüşme tarihi gir.")
        self.history()
        if self.composition is not None:
            if self.composition.fluid != self.composition_fluid():
                raise ValueError("Kompozisyon sıvı bilgisi ile anamnez uyuşmuyor.")
            calculate(p, self.composition)
        return self

    def composition_fluid(self):
        state = self.clinical.fluid
        return "affected" if state in ("edema", "ascites") else state

    def revise(self, **changes):
        # model_copy(update=...) yerine tüm taslağı yeniden doğrula.
        data = self.model_dump()
        data.update(changes)
        return Case.model_validate(data)

    def correct(self, **changes):
        p = Patient.model_validate({**self.patient.model_dump(), **changes})
        if p == self.patient:
            return self
        return self.revise(patient=p, composition=None, suitable=False)

    def clinical_update(self, updated):
        if updated.fluid != self.clinical.fluid:
            return self.revise(clinical=updated, composition=None, suitable=False)
        return self.revise(clinical=updated)


@dataclass
class Workspace:
    revision_id: str | None = None
    opened_plan: "Record | None" = None
    draft_id: str | None = None
    autosave: bool = False
    meal_lines: list = field(default_factory=list)
    daily_plan: list = field(default_factory=list)


class Session:
    """Labels select a workspace. Only its UUID owns the in-memory drafts."""
    def __init__(self):
        self.cases = {}
        self.active = None
        self._workspaces = {None: Workspace()}

    def find(self, name):
        label = name.strip().casefold()
        return next((key for key, case in self.cases.items()
                     if case.name.casefold() == label), None)

    def add(self, case, client_id=None):
        key = client_id or uuid4().hex
        if key in self.cases:
            raise ValueError("Bu kayıt oturumda zaten açık.")
        if self.find(case.name) is not None:
            raise ValueError("Bu etiket kullanılıyor. Başka bir vaka etiketi seç.")
        self.cases[key] = case
        self._workspaces[key] = Workspace()
        self.active = key

    def select(self, name):
        key = self.find(name)
        if key is None:
            raise ValueError("Vaka bulunamadı.")
        self.active = key

    @property
    def workspace(self):
        return self._workspaces[self.active]

    @property
    def current(self):
        return self.cases.get(self.active)

    def start_visit(self, case, revision):
        self.save(case)
        self._workspaces[self.active] = Workspace(revision_id=revision)

    def save(self, case):
        if self.current is None or case.name.casefold() != self.current.name.casefold():
            raise ValueError("Aktif vaka eşleşmiyor.")
        self.cases[self.active] = case
