from datetime import date

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models import AuditReview, Invoice, InvoiceStatus, RiskLevel


HIGH_RISK_THRESHOLD = 0.6
MEDIUM_RISK_THRESHOLD = 0.3


def build_dashboard_overview(db: Session, company) -> dict:
    """Aggregate dashboard statistics for one company account.

    Every query is filtered by ``company_id`` so the dashboard only ever
    reflects the authenticated company's own data.
    """

    invoices = db.query(Invoice).filter(Invoice.company_id == company.id)

    total_invoices = invoices.with_entities(
        func.count(Invoice.id)
    ).scalar() or 0

    total_amount = float(
        invoices.with_entities(
            func.coalesce(func.sum(Invoice.amount), 0)
        ).scalar() or 0
    )

    average_risk = invoices.with_entities(
        func.avg(Invoice.risk_score)
    ).scalar()
    average_risk = round(float(average_risk) * 100, 2) if average_risk else 0.0

    # Risk distribution derived from the stored model score.
    risk_level = case(
        (Invoice.risk_score >= HIGH_RISK_THRESHOLD, RiskLevel.HIGH.value),
        (Invoice.risk_score >= MEDIUM_RISK_THRESHOLD, RiskLevel.MEDIUM.value),
        else_=RiskLevel.LOW.value
    ).label("risk_level")

    risk_counts = dict(
        invoices.with_entities(
            risk_level,
            func.count(Invoice.id)
        ).group_by(
            risk_level
        ).all()
    )

    today = date.today()

    overdue_invoices = invoices.filter(
        Invoice.due_date.is_not(None),
        Invoice.due_date < today,
        Invoice.status.in_([
            InvoiceStatus.PENDING.value,
            InvoiceStatus.FLAGGED.value
        ])
    ).with_entities(func.count(Invoice.id)).scalar() or 0

    pending_invoices = invoices.filter(
        Invoice.status == InvoiceStatus.PENDING.value
    ).with_entities(func.count(Invoice.id)).scalar() or 0

    # Reviews recorded by this company.
    reviews = db.query(AuditReview).filter(
        AuditReview.company_id == company.id
    )

    company_review_count = reviews.with_entities(
        func.count(AuditReview.id)
    ).scalar() or 0

    last_review = reviews.with_entities(
        func.max(AuditReview.reviewed_at)
    ).scalar()

    return {
        "company": company,
        "total_invoices": total_invoices,
        "total_amount": round(total_amount, 2),
        "average_risk_score": average_risk,
        "pending_invoices": pending_invoices,
        "overdue_invoices": overdue_invoices,
        "risk_distribution": [
            {
                "level": level.value,
                "count": risk_counts.get(level.value, 0)
            }
            for level in RiskLevel
        ],
        "company_review_count": company_review_count,
        "last_review_at": last_review
    }
