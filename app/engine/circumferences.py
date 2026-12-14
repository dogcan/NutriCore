from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.patient import Patient


class Circumferences(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False
    )

    waist_cm: Decimal | None = Field(
        default=None,
        gt=0
    )

    hip_cm: Decimal | None = Field(
        default=None,
        gt=0
    )

    neck_cm: Decimal | None = Field(
        default=None,
        gt=0
    )

    arm_cm: Decimal | None = Field(
        default=None,
        gt=0
    )

    calf_cm: Decimal | None = Field(
        default=None,
        gt=0
    )


def ratios(patient: Patient, m: Circumferences):

    height = Decimal(str(patient.height_cm))

    if not height.is_finite() or height <= 0:
        raise ValueError("Geçersiz boy")

    if m.waist_cm is None:
        return None, None

    whr = (
        m.waist_cm / m.hip_cm
        if m.hip_cm is not None
        else None
    )

    whtr = m.waist_cm / height

    return whr, whtr