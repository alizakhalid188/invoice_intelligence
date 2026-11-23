"""Model metadata and performance read from the trained artifacts.

The training script stores the evaluation scores measured on the held-out test
split inside each ``.joblib`` artifact. This service exposes those recorded
scores (never hard-coded values) plus performance observed on the company's own
audited or labelled invoices.
"""

from __future__ import annotations

import math
from pathlib import Path

import joblib
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import AuditReview, Invoice
from app.ml.features import FEATURES
from app.services.prediction_service import MODEL_DIR, MODEL_FILES


MODEL_SPECS = [
    {
        "key": "logistic_regression",
        "name": "Logistic Regression",
        "algorithm": "LogisticRegression",
        "description": (
            "Scaled linear classifier with balanced class weights. It is the "
            "model used for invoice scoring and offers the best recall."
        ),
    },
    {
        "key": "naive_bayes",
        "name": "Gaussian Naive Bayes",
        "algorithm": "GaussianNB",
        "description": (
            "Probabilistic baseline that assumes feature independence. It is "
            "kept for benchmarking against the production model."
        ),
    },
]

PRIMARY_MODEL = "logistic_regression"

# Audit decisions that carry a ground-truth meaning. "flagged" asks for more
# information and therefore never counts towards accuracy.
RESOLVED_DECISIONS = {"approved", "rejected"}

MODEL_LABELS = {spec["key"]: spec["name"] for spec in MODEL_SPECS}


def model_label(key: str | None) -> str:
    if not key:
        return "Unknown model"

    return MODEL_LABELS.get(key, key)


def _clean_number(value) -> float | None:
    if value is None:
        return None

    try:
        number = float(value)
    except (TypeError, ValueError):
        return None

    return None if math.isnan(number) else round(number, 6)


def _artifact_metrics(artifact: dict) -> dict | None:
    raw = artifact.get("metrics") or artifact.get("metadata", {}).get("metrics")

    if not isinstance(raw, dict):
        return None

    return {
        "accuracy": _clean_number(raw.get("accuracy")),
        "precision": _clean_number(raw.get("precision")),
        "recall": _clean_number(raw.get("recall")),
        "f1_score": _clean_number(raw.get("f1_score")),
        "roc_auc": _clean_number(raw.get("roc_auc")),
        "pr_auc": _clean_number(raw.get("pr_auc")),
        "confusion_matrix": raw.get("confusion_matrix"),
        "test_rows": raw.get("test_rows"),
        "test_fraud_rows": raw.get("test_fraud_rows"),
        "test_normal_rows": raw.get("test_normal_rows"),
    }


def describe_model(spec: dict) -> dict:
    key = spec["key"]
    filename = MODEL_FILES[key]
    path: Path = MODEL_DIR / filename

    entry = {
        "key": key,
        "name": spec["name"],
        "algorithm": spec["algorithm"],
        "description": spec["description"],
        "status": "available",
        "features": FEATURES,
        "trained_at": None,
        "dataset": None,
        "rows": None,
        "fraud_rows": None,
        "metrics": None,
    }

    if not path.exists():
        entry["status"] = "missing"
        return entry

    try:
        artifact = joblib.load(path)
    except Exception:
        entry["status"] = "unreadable"
        return entry

    if not isinstance(artifact, dict):
        entry["status"] = "unreadable"
        return entry

    metadata = artifact.get("metadata") or {}
    metrics = _artifact_metrics(artifact)

    entry["features"] = artifact.get("features") or metadata.get("features") or FEATURES
    entry["trained_at"] = metadata.get("trained_at")
    entry["dataset"] = metadata.get("dataset")
    entry["rows"] = metadata.get("rows")
    entry["fraud_rows"] = metadata.get("fraud_rows")
    entry["metrics"] = metrics
    entry["status"] = "available" if metrics else "metrics_unavailable"

    return entry


def _latest_reviews(db: Session, company_id: int) -> dict[int, AuditReview]:
    reviews = (
        db.query(AuditReview)
        .filter(AuditReview.company_id == company_id)
        .order_by(AuditReview.reviewed_at.asc(), AuditReview.id.asc())
        .all()
    )

    return {review.invoice_id: review for review in reviews}


def _usage(db: Session, company_id: int) -> list[dict]:
    rows = (
        db.query(Invoice.model_used, func.count(Invoice.id))
        .filter(
            Invoice.company_id == company_id,
            Invoice.model_used.is_not(None),
        )
        .group_by(Invoice.model_used)
        .all()
    )

    counts = {model_key: count for model_key, count in rows}

    return [
        {
            "key": spec["key"],
            "name": spec["name"],
            "count": int(counts.get(spec["key"], 0)),
        }
        for spec in MODEL_SPECS
    ]


def build_live_performance(db: Session, company_id: int) -> dict:
    invoices = db.query(Invoice).filter(Invoice.company_id == company_id)

    total_scored = invoices.filter(
        Invoice.model_used.is_not(None)
    ).with_entities(func.count(Invoice.id)).scalar() or 0

    high_risk = invoices.filter(
        Invoice.risk_level == "High"
    ).with_entities(func.count(Invoice.id)).scalar() or 0

    latest = _latest_reviews(db, company_id)

    reviewed_ids = {
        invoice_id
        for invoice_id, review in latest.items()
        if review.decision in RESOLVED_DECISIONS
    }

    high_risk_conditions = [Invoice.risk_level == "High"]

    if reviewed_ids:
        high_risk_conditions.append(Invoice.id.notin_(reviewed_ids))

    unreviewed_high_risk = invoices.filter(
        *high_risk_conditions
    ).with_entities(func.count(Invoice.id)).scalar() or 0

    # Ground-truth labels exist only for invoices imported from a labelled
    # dataset. Compare the stored model prediction with that label.
    labelled = (
        invoices.filter(Invoice.is_fraud.is_not(None))
        .with_entities(Invoice.prediction, Invoice.is_fraud)
        .all()
    )

    labeled_correct = sum(
        1
        for prediction, is_fraud in labelled
        if (prediction == "Suspicious") == bool(is_fraud)
    )

    # Human audit decisions are ongoing ground truth for uploads, which have no
    # is_fraud label. "flagged" is excluded because it is not a verdict.
    audit_rows = (
        db.query(AuditReview, Invoice)
        .join(Invoice, AuditReview.invoice_id == Invoice.id)
        .filter(
            AuditReview.company_id == company_id,
            Invoice.company_id == company_id,
        )
        .all()
    )

    resolved_reviews = 0
    audit_correct = 0

    for review, invoice in audit_rows:
        if review.decision not in RESOLVED_DECISIONS:
            continue

        resolved_reviews += 1
        expected = "Normal" if review.decision == "approved" else "Suspicious"

        if invoice.prediction == expected:
            audit_correct += 1

    return {
        "total_scored_invoices": int(total_scored),
        "model_usage": _usage(db, company_id),
        "labeled_invoices": len(labelled),
        "labeled_correct": labeled_correct,
        "labeled_accuracy": (
            round(labeled_correct / len(labelled), 4) if labelled else None
        ),
        "audited_invoices": len(audit_rows),
        "resolved_reviews": resolved_reviews,
        "audit_correct": audit_correct,
        "audit_accuracy": (
            round(audit_correct / resolved_reviews, 4)
            if resolved_reviews
            else None
        ),
        "high_risk_invoices": int(high_risk),
        "unreviewed_high_risk": int(unreviewed_high_risk),
    }


def build_model_performance(db: Session, company_id: int) -> dict:
    return {
        "primary_model": PRIMARY_MODEL,
        "models": [describe_model(spec) for spec in MODEL_SPECS],
        "live": build_live_performance(db, company_id),
    }
