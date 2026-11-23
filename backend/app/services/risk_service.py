"""Aggregations behind the risk analysis view.

The dashboard shows headline counts; this service explains *why* the risk is
distributed the way it is: which indicators fire most often, which vendors
concentrate the risk and how the portfolio trended over recent months.
"""

from __future__ import annotations

from collections import Counter
from datetime import date

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.models import Invoice, RiskLevel


def _month_key(value: date) -> str:
    return f"{value.year:04d}-{value.month:02d}"


def _month_label(year: int, month: int) -> str:
    return date(year, month, 1).strftime("%b %Y")


def _recent_months(count: int = 6) -> list[tuple[int, int]]:
    today = date.today()
    months: list[tuple[int, int]] = []

    year, month = today.year, today.month

    for _ in range(count):
        months.append((year, month))
        month -= 1

        if month == 0:
            month = 12
            year -= 1

    return list(reversed(months))


def build_risk_analysis(db: Session, company_id: int) -> dict:
    invoices = db.query(Invoice).filter(Invoice.company_id == company_id)

    total_invoices = invoices.with_entities(
        func.count(Invoice.id)
    ).scalar() or 0

    scored_invoices = invoices.filter(
        Invoice.risk_score.is_not(None)
    ).with_entities(func.count(Invoice.id)).scalar() or 0

    average_risk = invoices.with_entities(
        func.avg(Invoice.risk_score)
    ).scalar()
    average_risk = round(float(average_risk) * 100, 2) if average_risk else 0.0

    level_counts = dict(
        invoices.with_entities(Invoice.risk_level, func.count(Invoice.id))
        .group_by(Invoice.risk_level)
        .all()
    )

    high_risk_count = int(level_counts.get(RiskLevel.HIGH.value, 0))
    medium_risk_count = int(level_counts.get(RiskLevel.MEDIUM.value, 0))
    low_risk_count = int(level_counts.get(RiskLevel.LOW.value, 0))

    total_amount = float(
        invoices.with_entities(
            func.coalesce(func.sum(Invoice.amount), 0)
        ).scalar() or 0
    )

    high_risk_amount = float(
        invoices.filter(Invoice.risk_level == RiskLevel.HIGH.value)
        .with_entities(func.coalesce(func.sum(Invoice.amount), 0))
        .scalar() or 0
    )

    # Indicator frequencies are stored as a JSON list per invoice, so they are
    # counted in Python. This keeps the query portable across database engines.
    indicator_counts: Counter[str] = Counter()

    for (indicators,) in db.query(Invoice.risk_indicators).filter(
        Invoice.company_id == company_id,
        Invoice.risk_indicators.is_not(None),
    ).all():
        if isinstance(indicators, list):
            indicator_counts.update(
                str(indicator) for indicator in indicators if indicator
            )

    high_case = func.sum(
        case((Invoice.risk_level == RiskLevel.HIGH.value, 1), else_=0)
    ).label("high_risk_count")

    vendor_rows = (
        db.query(
            Invoice.vendor_name,
            func.count(Invoice.id).label("invoice_count"),
            high_case,
            func.avg(Invoice.risk_score).label("average_risk"),
            func.coalesce(func.sum(Invoice.amount), 0).label("total_amount"),
        )
        .filter(Invoice.company_id == company_id)
        .group_by(Invoice.vendor_name)
        .order_by(high_case.desc(), func.avg(Invoice.risk_score).desc())
        .limit(8)
        .all()
    )

    top_invoices = (
        invoices.filter(Invoice.risk_score.is_not(None))
        .order_by(Invoice.risk_score.desc(), Invoice.invoice_date.desc())
        .limit(10)
        .all()
    )

    # Monthly trend for the last six months, including empty months so the
    # chart never implies data exists when it does not.
    months = _recent_months()
    buckets = {
        f"{year:04d}-{month:02d}": {
            "count": 0,
            "high": 0,
            "risk_total": 0.0,
            "risk_count": 0,
        }
        for year, month in months
    }

    for invoice_date, risk_score, risk_level in db.query(
        Invoice.invoice_date,
        Invoice.risk_score,
        Invoice.risk_level,
    ).filter(Invoice.company_id == company_id).all():
        if invoice_date is None:
            continue

        bucket = buckets.get(_month_key(invoice_date))

        if bucket is None:
            continue

        bucket["count"] += 1

        if risk_level == RiskLevel.HIGH.value:
            bucket["high"] += 1

        if risk_score is not None:
            bucket["risk_total"] += float(risk_score) * 100
            bucket["risk_count"] += 1

    trend = [
        {
            "month": key,
            "label": _month_label(year, month),
            "invoice_count": buckets[key]["count"],
            "high_risk_count": buckets[key]["high"],
            "average_risk_score": (
                round(
                    buckets[key]["risk_total"] / buckets[key]["risk_count"],
                    2,
                )
                if buckets[key]["risk_count"]
                else 0.0
            ),
        }
        for (year, month), key in zip(months, buckets)
    ]

    return {
        "total_invoices": int(total_invoices),
        "scored_invoices": int(scored_invoices),
        "average_risk_score": average_risk,
        "high_risk_count": high_risk_count,
        "medium_risk_count": medium_risk_count,
        "low_risk_count": low_risk_count,
        "total_amount": round(total_amount, 2),
        "high_risk_amount": round(high_risk_amount, 2),
        "distribution": [
            {
                "level": level.value,
                "count": int(level_counts.get(level.value, 0)),
            }
            for level in RiskLevel
        ],
        "indicators": [
            {"indicator": indicator, "count": count}
            for indicator, count in indicator_counts.most_common(10)
        ],
        "vendors": [
            {
                "vendor_name": vendor_name,
                "invoice_count": int(invoice_count),
                "high_risk_count": int(high_risk_count or 0),
                "average_risk_score": round(float(average_risk or 0) * 100, 2),
                "total_amount": round(float(total_amount or 0), 2),
            }
            for (
                vendor_name,
                invoice_count,
                high_risk_count,
                average_risk,
                total_amount,
            ) in vendor_rows
        ],
        "top_invoices": top_invoices,
        "trend": trend,
    }
