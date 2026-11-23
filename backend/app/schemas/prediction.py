from pydantic import BaseModel, Field


class InvoicePredictionRequest(BaseModel):
    invoice_amount: float = Field(gt=0)
    tax_rate: float = Field(ge=0, le=1)

    vendor_age_days: int = Field(ge=0)
    vendor_invoice_count: int = Field(ge=0)
    invoices_last_30_days: int = Field(ge=0)

    amount_deviation_ratio: float = Field(gt=0)

    payment_terms_days: int = Field(gt=0)
    days_until_due: int = Field(ge=0)

    is_weekend: int = Field(ge=0, le=1)

    # Optional vendor identity. When supplied, the prediction also checks
    # whether the vendor is registered and appends the result as an
    # additional risk indicator.
    vendor_name: str | None = Field(default=None, max_length=150)
    tax_number: str | None = Field(default=None, max_length=100)
    email: str | None = Field(default=None, max_length=150)
