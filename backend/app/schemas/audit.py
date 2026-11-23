from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.invoice import InvoiceResponse


AuditDecision = Literal["approved", "rejected", "flagged"]

AUDIT_DECISIONS: tuple[str, ...] = ("approved", "rejected", "flagged")


class AuditReviewCreate(BaseModel):
    invoice_id: int

    # approved  -> invoice is legitimate (the model's "Normal" is right)
    # rejected  -> fraud/suspicious confirmed (the model's "Suspicious" is right)
    # flagged   -> needs more information; excluded from accuracy
    decision: AuditDecision
    comments: str | None = Field(default=None, max_length=2000)

    @field_validator("comments")
    @classmethod
    def clean_comments(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()

        return value or None


class AuditReviewResponse(BaseModel):
    id: int
    invoice_id: int
    decision: AuditDecision
    comments: str | None = None
    reviewed_at: datetime | None = None


class AuditQueueItem(BaseModel):
    invoice: InvoiceResponse
    review: AuditReviewResponse | None = None


class AuditStats(BaseModel):
    total: int
    needs_review: int
    reviewed: int
    high_risk: int
    medium_risk: int

    approved: int
    rejected: int
    flagged: int


class AuditQueueResponse(BaseModel):
    total: int
    limit: int
    offset: int
    stats: AuditStats
    items: list[AuditQueueItem]


class AuditHistoryResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[AuditQueueItem]
