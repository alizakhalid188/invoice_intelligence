from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


VendorStatusValue = Literal["active", "inactive", "blocked"]


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None

    value = value.strip()

    return value or None


class VendorCreate(BaseModel):
    vendor_name: str = Field(min_length=2, max_length=150)
    email: EmailStr | None = None
    tax_number: str | None = Field(default=None, max_length=100)
    status: VendorStatusValue = "active"
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("vendor_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()

        if len(value) < 2:
            raise ValueError("Vendor name must be at least 2 characters long.")

        return value

    @field_validator("tax_number", "notes")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        return _clean_optional(value)


class VendorUpdate(BaseModel):
    vendor_name: str | None = Field(default=None, min_length=2, max_length=150)
    email: EmailStr | None = None
    tax_number: str | None = Field(default=None, max_length=100)
    status: VendorStatusValue | None = None
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("vendor_name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if len(value) < 2:
            raise ValueError("Vendor name must be at least 2 characters long.")

        return value

    @field_validator("tax_number", "notes")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        return _clean_optional(value)


class VendorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vendor_name: str
    email: str | None = None
    tax_number: str | None = None
    status: VendorStatusValue
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class VendorListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[VendorResponse]
    status_counts: dict[str, int]


class VendorVerificationResponse(BaseModel):
    """Result of checking whether a vendor exists in the registry.

    ``matched_on`` says which identity field matched, which lets a reviewer
    spot an invoice whose name differs from the registered record even though
    its tax number or email matched.
    """

    registered: bool
    is_trusted: bool
    matched_on: Literal["name", "tax_number", "email"] | None = None
    status: VendorStatusValue | None = None
    vendor_id: int | None = None
    vendor: VendorResponse | None = None
    indicators: list[str] = Field(default_factory=list)
