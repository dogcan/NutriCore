from pydantic import BaseModel, Field


class Patient(BaseModel):
    age: int = Field(gt=0, le=120)
    gender: str
    height_cm: float = Field(gt=0)
    weight_kg: float = Field(gt=0)