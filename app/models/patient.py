from pydantic import BaseModel, ConfigDict, Field


class Patient(BaseModel):
    model_config = ConfigDict(frozen=True, allow_inf_nan=False, revalidate_instances="always")

    age: int = Field(gt=0, le=120)
    gender: str
    height_cm: float = Field(gt=0)
    weight_kg: float = Field(gt=0)