"""Workspace notifications derived from live data.

There is no separate notifications table: every item is computed from invoices,
the vendor registry, audit reviews and the trained model artifacts. That keeps
the feed truthful — if an alert disappears, it is because the underlying issue
was resolved.

Read/unread state is intentionally a UI concern; the backend only describes what
needs attention right now.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import AuditReview, Company, Invoice, InvoiceStatus, Vendor
from app.services.audit_service import build_audit_stats
from app.services.model_service import MODEL_SPECS, describe_model


SEVERITY_ORDER = {"critical": 0, "warning": 1, "info": 2, "success": 3}


def build_notification_feed(db: Session, company: Company) -> dict:
    today = date.today()
    stats = build_audit_stats(db, company.id)

    invoices = db.query(Invoice).filter(Invoice.company_id == company.id)

    overdue = invoices.filter(
        Invoice.due_date.is_not(None),
        Invoice.due_date < today,
        Invoice.status.in_(
            [InvoiceStatus.PENDING.value, InvoiceStatus.FLAGGED.value]
        ),
    ).with_entities(func.count(Invoice.id)).scalar() or 0

    pending = invoices.filter(
        Invoice.status == InvoiceStatus.PENDING.value
    ).with_entities(func.count(Invoice.id)).scalar() or 0

    invoice_vendor_keys = {
        key
        for (key,) in invoices.with_entities(Invoice.vendor_key).distinct().all()
        if key
    }

    registered_keys = {
        key
        for (key,) in db.query(Vendor.vendor_key).filter(
            Vendor.company_id == company.id
        ).all()
    }

    unregistered_vendors = invoice_vendor_keys - registered_keys

    last_review = (
        db.query(func.max(AuditReview.reviewed_at))
        .filter(AuditReview.company_id == company.id)
        .scalar()
    )

    week_ago = datetime.now(timezone.utc) - timedelta(days=7)

    recent_reviews = (
        db.query(func.count(AuditReview.id))
        .filter(
            AuditReview.company_id == company.id,
            AuditReview.reviewed_at >= week_ago,
        )
        .scalar()
        or 0
    )

    items: list[dict] = []

    if stats["needs_review"] > 0:
        items.append(
            {
                "id": "audit-needed",
                "type": "audit",
                "severity": "critical" if stats["high_risk"] else "warning",
                "title": "Invoices are waiting for an audit decision",
                "message": (
                    f"{stats['needs_review']} risky invoice"
                    f"{'' if stats['needs_review'] == 1 else 's'} "
                    f"need review, including {stats['high_risk']} high-risk."
                ),
                "count": stats["needs_review"],
                "action_path": "/dashboard/audit-reviews",
                "created_at": None,
            }
        )

    if overdue > 0:
        items.append(
            {
                "id": "overdue",
                "type": "overdue",
                "severity": "warning",
                "title": "Overdue invoices need attention",
                "message": (
                    f"{overdue} unpaid invoice"
                    f"{'' if overdue == 1 else 's'} passed the due date "
                    "while still pending or flagged."
                ),
                "count": int(overdue),
                "action_path": "/dashboard/invoices",
                "created_at": None,
            }
        )

    if unregistered_vendors:
        items.append(
            {
                "id": "unregistered-vendors",
                "type": "vendor",
                "severity": "warning",
                "title": "Unregistered vendors found in your invoices",
                "message": (
                    f"{len(unregistered_vendors)} vendor"
                    f"{'' if len(unregistered_vendors) == 1 else 's'} "
                    "appear in invoices but are missing from the registry."
                ),
                "count": len(unregistered_vendors),
                "action_path": "/dashboard/vendors",
                "created_at": None,
            }
        )

    missing_models = [
        spec["name"]
        for spec in MODEL_SPECS
        if describe_model(spec)["status"] in {"missing", "unreadable"}
    ]

    unmeasured_models = [
        spec["name"]
        for spec in MODEL_SPECS
        if describe_model(spec)["status"] == "metrics_unavailable"
    ]

    if missing_models:
        items.append(
            {
                "id": "model-missing",
                "type": "model",
                "severity": "critical",
                "title": "A scoring model is unavailable",
                "message": (
                    f"{', '.join(missing_models)} could not be loaded. "
                    "Train the models before uploading invoices."
                ),
                "count": len(missing_models),
                "action_path": "/dashboard/model-performance",
                "created_at": None,
            }
        )
    elif unmeasured_models:
        items.append(
            {
                "id": "model-metrics-missing",
                "type": "model",
                "severity": "warning",
                "title": "Model accuracy has not been recorded",
                "message": (
                    f"{', '.join(unmeasured_models)} predate metric recording. "
                    "Retrain to capture real held-out accuracy."
                ),
                "count": len(unmeasured_models),
                "action_path": "/dashboard/model-performance",
                "created_at": None,
            }
        )

    if recent_reviews:
        items.append(
            {
                "id": "recent-audits",
                "type": "audit",
                "severity": "success",
                "title": "Audit decisions recorded this week",
                "message": (
                    f"{recent_reviews} invoice"
                    f"{'' if recent_reviews == 1 else 's'} "
                    "received a human decision in the last seven days."
                ),
                "count": int(recent_reviews),
                "action_path": "/dashboard/audit-reviews",
                "created_at": last_review,
            }
        )

    if not items:
        if pending:
            message = (
                f"{pending} pending invoice"
                f"{'' if pending == 1 else 's'} are queued, but nothing is "
                "overdue or risky."
            )
        else:
            message = "No risky invoices, overdue payments or registry gaps."

        items.append(
            {
                "id": "all-clear",
                "type": "system",
                "severity": "success",
                "title": "You are all caught up",
                "message": message,
                "count": 0,
                "action_path": "/dashboard/upload",
                "created_at": None,
            }
        )

    items.sort(key=lambda item: SEVERITY_ORDER.get(item["severity"], 9))

    severity_counts = {
        severity: sum(1 for item in items if item["severity"] == severity)
        for severity in SEVERITY_ORDER
    }

    return {
        "generated_at": datetime.now(timezone.utc),
        "total": len(items),
        "critical_count": severity_counts["critical"],
        "warning_count": severity_counts["warning"],
        "info_count": severity_counts["info"],
        "success_count": severity_counts["success"],
        "items": items,
    }
