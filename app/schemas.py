from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

VALID_STATES = ("New York", "California", "Florida")


class PredictionCreate(BaseModel):
    startup_name: Optional[str] = Field(default="Untitled Venture", max_length=140)
    rd_spend: float = Field(..., ge=0, le=10_000_000)
    administration: float = Field(..., ge=0, le=10_000_000)
    marketing_spend: float = Field(..., ge=0, le=10_000_000)
    state: Literal["New York", "California", "Florida"]

    @field_validator("startup_name")
    @classmethod
    def clean_name(cls, v: Optional[str]) -> str:
        text = (v or "").strip()
        return text if text else "Untitled Venture"


class PredictionUpdate(PredictionCreate):
    pass


class ProfileUpdate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    company_name: Optional[str] = Field(default="", max_length=140)
    bio: Optional[str] = Field(default="", max_length=500)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)


class AdminResetDecision(BaseModel):
    admin_note: Optional[str] = Field(default="", max_length=300)
