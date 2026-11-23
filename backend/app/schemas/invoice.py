from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int

    vendor_name: str
    vendor_email: str | None = None
    tax_number: str | None = None

    invoice_number: str
    invoice_date: date
    due_date: date | None = None

    amount: float
    tax_amount: float

    status: str
    is_duplicate: bool

    risk_score: float | None = None
    risk_level: str | None = None
    prediction: str | None = None
    model_used: str | None = None
    risk_indicators: list[str] | None = None

    # Verified against the vendor registry when the invoice is listed. The
    # registry is authoritative, so this is not frozen at ingestion time.
    vendor_registered: bool | None = None

    # Present only for invoices imported from a labelled dataset.
    is_fraud: bool | None = None

    created_at: datetime


class InvoiceListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[InvoiceResponse]
