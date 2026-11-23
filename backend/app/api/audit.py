from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_company
from app.database.connection import get_db
from app.models import Company
from app.schemas.audit import (
    AuditHistoryResponse,
    AuditQueueResponse,
    AuditReviewCreate,
    AuditReviewResponse,
)
from app.services.audit_service import (
    build_audit_queue,
    list_audit_history,
    record_review,
)


router = APIRouter()

QueueFilter = Literal["needs_review", "reviewed", "all"]
RiskFilter = Literal["High", "Medium", "Low"]


@router.get("", response_model=AuditQueueResponse)
def audit_queue(
    status_filter: QueueFilter = Query("needs_review", alias="status"),
    risk_level: RiskFilter | None = Query(None),
    search: str | None = Query(None, max_length=150),
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    """Risky invoices with their latest audit decision."""

    if status_filter not in {"needs_review", "reviewed", "all"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="status must be needs_review, reviewed or all.",
        )

    return build_audit_queue(
        db,
        current_company.id,
        status_filter=status_filter,
        risk_level=risk_level,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/history", response_model=AuditHistoryResponse)
def audit_history(
    limit: int = Query(25, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    return list_audit_history(
        db,
        current_company.id,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=AuditReviewResponse)
def record_audit_review(
    payload: AuditReviewCreate,
    db: Session = Depends(get_db),
    current_company: Company = Depends(get_current_company),
):
    """Create or update the company's decision for one invoice."""

    return record_review(db, current_company.id, payload)
