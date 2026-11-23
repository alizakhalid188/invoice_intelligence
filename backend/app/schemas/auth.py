import re

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None

    value = value.strip()

    return value or None


class CompanyOnboardRequest(BaseModel):
    """Self-service onboarding payload for a company account."""

    company_name: str = Field(min_length=2, max_length=150)
    contact_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    phone: str | None = Field(default=None, max_length=40)
    website: str | None = Field(default=None, max_length=200)
    industry: str | None = Field(default=None, max_length=80)
    registration_number: str | None = Field(default=None, max_length=100)
    tax_number: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, max_length=80)
    address: str | None = Field(default=None, max_length=1000)
    monthly_invoice_volume: str | None = Field(default=None, max_length=40)

    @field_validator("company_name", "contact_name")
    @classmethod
    def strip_required(cls, value: str) -> str:
        value = value.strip()

        if len(value) < 2:
            raise ValueError("This field must be at least 2 characters long.")

        return value

    @field_validator(
        "phone",
        "website",
        "industry",
        "registration_number",
        "tax_number",
        "country",
        "address",
        "monthly_invoice_volume",
    )
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        return _clean_optional(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
            raise ValueError(
                "Password must contain at least one letter and one number."
            )

        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class CompanyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_name: str
    slug: str
    contact_name: str
    email: EmailStr

    phone: str | None = None
    website: str | None = None
    industry: str | None = None
    registration_number: str | None = None
    tax_number: str | None = None
    country: str | None = None
    address: str | None = None
    monthly_invoice_volume: str | None = None

    status: str
    onboarded_at: datetime
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    company: CompanyResponse
