from datetime import datetime
import re
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(
        min_length=8,
        max_length=128,
    )
    confirm_password: str

    @field_validator("password")
    @classmethod
    def password_has_mixed_case_and_digit(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be no more than 72 UTF-8 bytes")
        if not (
            re.search(r"[a-z]", value)
            and re.search(r"[A-Z]", value)
            and re.search(r"\d", value)
        ):
            raise ValueError("Password must contain lowercase, uppercase, and numeric characters")
        return value

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CustomerBase(BaseModel):
    customer_id: str = Field(min_length=1, max_length=100)
    gender: Optional[str] = None
    senior_citizen: Optional[int] = Field(default=None, ge=0, le=1)
    partner: Optional[str] = None
    dependents: Optional[str] = None
    tenure: int = Field(default=0, ge=0)
    phone_service: Optional[str] = None
    multiple_lines: Optional[str] = None
    internet_service: Optional[str] = None
    online_security: Optional[str] = None
    online_backup: Optional[str] = None
    device_protection: Optional[str] = None
    tech_support: Optional[str] = None
    streaming_tv: Optional[str] = None
    streaming_movies: Optional[str] = None
    contract: Optional[str] = None
    paperless_billing: Optional[str] = None
    payment_method: Optional[str] = None
    monthly_charges: float = Field(ge=0)
    total_charges: Optional[float] = Field(default=None, ge=0)
    historical_churn: Optional[str] = Field(default=None)

    @model_validator(mode="after")
    def validate_historical_churn(self):
        if self.historical_churn not in (None, "", "Yes", "No"):
            raise ValueError("historical_churn must be Yes, No, or unknown")
        return self


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(CustomerBase):
    pass


class CustomerResponse(CustomerBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PredictionRequest(CustomerBase):
    customer_id: str = "PREDICT-INDIVIDUAL"


class CampaignCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: Optional[str] = None
    status: Literal["Draft", "Active", "Completed", "Cancelled"] = "Draft"


class CampaignUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    description: Optional[str] = None
    status: Optional[Literal["Draft", "Active", "Completed", "Cancelled"]] = None


class CampaignAssignment(BaseModel):
    customer_id: int
    status: Literal[
        "Pending", "Contacted", "Responded", "Retained", "Churned", "No Response"
    ] = "Pending"
    follow_up_notes: Optional[str] = None
    outcome: Optional[Literal["Retained", "Churned", "No Response"]] = None
