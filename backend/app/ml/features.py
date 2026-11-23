"""Canonical feature schema shared by training and inference.

Keeping the feature list and the engineered-feature maths in one module is
important: ``train_model.py`` fits models on exactly these columns and
``prediction_service.py`` rebuilds them at request time. If the two ever
disagree the model silently receives the wrong inputs, so both import from
here instead of redefining the logic.
"""

RAW_FEATURES = [
    "invoice_amount",
    "tax_rate",
    "vendor_age_days",
    "vendor_invoice_count",
    "invoices_last_30_days",
    "amount_deviation_ratio",
    "payment_terms_days",
    "days_until_due",
    "is_weekend",
]

ENGINEERED_FEATURES = [
    "is_new_vendor",
    "unusual_amount_score",
    "rapid_invoicing_score",
]

FEATURES = RAW_FEATURES + ENGINEERED_FEATURES

TARGET = "is_fraud"

# Thresholds behind the engineered features. Exposed as constants so the
# explanation text in the prediction service stays in sync with the model.
NEW_VENDOR_THRESHOLD_DAYS = 90
UNUSUAL_AMOUNT_BASELINE = 1.5
RAPID_INVOICING_BASELINE = 3

# Default values used when a source dataset has no column for a feature and it
# cannot be derived from other columns. They are deliberately neutral.
FEATURE_DEFAULTS = {
    "invoice_amount": 0.0,
    "tax_rate": 0.0,
    "vendor_age_days": 365,
    "vendor_invoice_count": 1,
    "invoices_last_30_days": 0,
    "amount_deviation_ratio": 1.0,
    "payment_terms_days": 30,
    "days_until_due": 30,
    "is_weekend": 0,
}


def engineer_features(frame):
    """Return a copy of ``frame`` with the three engineered columns added."""

    frame = frame.copy()

    frame["is_new_vendor"] = (
        frame["vendor_age_days"] < NEW_VENDOR_THRESHOLD_DAYS
    ).astype(int)

    frame["unusual_amount_score"] = (
        frame["amount_deviation_ratio"] - UNUSUAL_AMOUNT_BASELINE
    ).clip(lower=0)

    frame["rapid_invoicing_score"] = (
        frame["invoices_last_30_days"] - RAPID_INVOICING_BASELINE
    ).clip(lower=0)

    return frame


def engineer_record(record: dict) -> dict:
    """Add the engineered features to a single prediction request dict."""

    record = dict(record)

    record["is_new_vendor"] = int(
        record["vendor_age_days"] < NEW_VENDOR_THRESHOLD_DAYS
    )

    record["unusual_amount_score"] = max(
        record["amount_deviation_ratio"] - UNUSUAL_AMOUNT_BASELINE,
        0,
    )

    record["rapid_invoicing_score"] = max(
        record["invoices_last_30_days"] - RAPID_INVOICING_BASELINE,
        0,
    )

    return record
