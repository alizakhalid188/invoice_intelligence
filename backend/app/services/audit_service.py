"""Audit queue and human review decisions.

An audit review is the company's verdict on an invoice. The queue contains the
invoices the model considers risky (High/Medium) plus anything already marked as
flagged, so a reviewer always starts with the records that matter most.

A resolved decision (``approved`` or ``rejected``) is real ground truth for the
model performance view; ``flagged`` means "needs more information" and is
deliberately excluded from accuracy calculations.
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models import AuditReview, Invoice, InvoiceStatus
from app.schemas.audit import AuditReviewCreate
from app.services.model_service import RESOLVED_DECISIONS


RISKY_LEVELS = ("High", "Medium")


def _scope(db: Session, company_id: int, search: str | None, risk_level: str | None):
    query = db.query(Invoice).filter(
        Invoice.company_id == company_id,
        or_(
            Invoice.risk_level.in_(RISKY_LEVELS),
            Invoice.status == InvoiceStatus.FLAGGED.value,
        ),
    )

    if risk_level:
        query = query.filter(Invoice.risk_level == risk_level)

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Invoice.vendor_name.ilike(term),
                Invoice.invoice_number.ilike(term),
            )
        )

    return query


def _latest_reviews(db: Session, company_id: int) -> dict[int, AuditReview]:
    reviews = (
        db.query(AuditReview)
        .filter(AuditReview.company_id == company_id)
        .order_by(AuditReview.reviewed_at.asc(), AuditReview.id.asc())
        .all()
    )

    return {review.invoice_id: review for review in reviews}


def _stats(db: Session, company_id: int, search: str | None) -> dict:
    scope = _scope(db, company_id, search, risk_level=None)
    scope_ids = [invoice_id for (invoice_id,) in scope.with_entities(Invoice.id).all()]

    latest = _latest_reviews(db, company_id)
    resolved_ids = {
        invoice_id
        for invoice_id in scope_ids
        if invoice_id in latest
        and latest[invoice_id].decision in RESOLVED_DECISIONS
    }

    level_counts = dict(
        scope.with_entities(Invoice.risk_level, func.count(Invoice.id))
        .group_by(Invoice.risk_level)
        .all()
    )

    decisions = {"approved": 0, "rejected": 0, "flagged": 0}

    for invoice_id in scope_ids:
        review = latest.get(invoice_id)

        if review and review.decision in decisions:
            decisions[review.decision] += 1

    reviewed = len(resolved_ids)

    return {
        "total": len(scope_ids),
        "needs_review": len(scope_ids) - reviewed,
        "reviewed": reviewed,
        "high_risk": int(level_counts.get("High", 0)),
        "medium_risk": int(level_counts.get("Medium", 0)),
        "approved": decisions["approved"],
        "rejected": decisions["rejected"],
        "flagged": decisions["flagged"],
    }


def build_audit_queue(
    db: Session,
    company_id: int,
    status_filter: str | None = "needs_review",
    risk_level: str | None = None,
    search: str | None = None,
    limit: int = 25,
    offset: int = 0,
) -> dict:
    base = _scope(db, company_id, search, risk_level)
    latest = _latest_reviews(db, company_id)

    resolved_ids = {
        invoice_id
        for invoice_id, review in latest.items()
        if review.decision in RESOLVED_DECISIONS
    }

    if status_filter == "needs_review" and resolved_ids:
        base = base.filter(Invoice.id.notin_(resolved_ids))
    elif status_filter == "reviewed":
        if resolved_ids:
            base = base.filter(Invoice.id.in_(resolved_ids))
        else:
            base = base.filter(Invoice.id.is_(None))

    total = base.with_entities(func.count(Invoice.id)).scalar() or 0

    items = (
        base.order_by(
            Invoice.risk_score.desc(),
            Invoice.invoice_date.desc(),
            Invoice.id.desc(),
        )
        .offset(offset)
        .limit(limit)
        .all()
    )

    return {
        "total": int(total),
        "limit": limit,
        "offset": offset,
        "stats": _stats(db, company_id, search),
        "items": [
            {
                "invoice": invoice,
                "review": latest.get(invoice.id),
            }
            for invoice in items
        ],
    }


def record_review(db: Session, company_id: int, payload: AuditReviewCreate) -> dict:
    invoice = (
        db.query(Invoice)
        .filter(
            Invoice.id == payload.invoice_id,
            Invoice.company_id == company_id,
        )
        .first()
    )

    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found.",
        )

    review = (
        db.query(AuditReview)
        .filter(
            AuditReview.invoice_id == invoice.id,
            AuditReview.company_id == company_id,
        )
        .order_by(AuditReview.reviewed_at.desc(), AuditReview.id.desc())
        .first()
    )

    now = datetime.now(timezone.utc)

    if review is None:
        review = AuditReview(
            invoice_id=invoice.id,
            company_id=company_id,
            decision=payload.decision,
            comments=payload.comments,
            reviewed_at=now,
        )
        db.add(review)
    else:
        review.decision = payload.decision
        review.comments = payload.comments
        review.reviewed_at = now

    # Keep the invoice's own status aligned with the audit verdict so the
    # invoices view and dashboard reflect the decision too.
    invoice.status = payload.decision

    db.commit()
    db.refresh(review)

    return review


def list_audit_history(
    db: Session,
    company_id: int,
    limit: int = 25,
    offset: int = 0,
) -> dict:
    query = (
        db.query(AuditReview, Invoice)
        .join(Invoice, AuditReview.invoice_id == Invoice.id)
        .filter(
            AuditReview.company_id == company_id,
            Invoice.company_id == company_id,
        )
        .order_by(AuditReview.reviewed_at.desc(), AuditReview.id.desc())
    )

    total = query.count()

    rows = query.offset(offset).limit(limit).all()

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [
            {
                "invoice": invoice,
                "review": review,
            }
            for review, invoice in rows
        ],
    }


def build_audit_stats(db: Session, company_id: int) -> dict:
    return _stats(db, company_id, search=None)
