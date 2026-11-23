import math

import pandas as pd

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ml.features import engineer_record
from app.models import Invoice, InvoiceStatus
from app.services.prediction_service import predict_invoice_risk
from app.services.vendor_service import verify_vendor


def clean_value(value):
    if pd.isna(value):
        return None

    value = str(value).strip()

    return value if value else None


def normalise_key(value: str) -> str:
    return value.strip().casefold()


def get_vendor_history(db, company_id, vendor_key, invoice_date, amount):
    """Behavioural features for a vendor, keyed by its normalised name.

    History is scoped to the company so one tenant's invoices never influence
    another tenant's risk score.
    """

    # Only use invoices dated before the current invoice.
    history = db.query(
        func.count(Invoice.id),
        func.avg(Invoice.amount),
    ).filter(
        Invoice.company_id == company_id,
        Invoice.vendor_key == vendor_key,
        Invoice.invoice_date < invoice_date,
    ).one()

    vendor_invoice_count = int(history[0] or 0)
    average_amount = float(history[1]) if history[1] else None

    recent_count = db.query(
        func.count(Invoice.id)
    ).filter(
        Invoice.company_id == company_id,
        Invoice.vendor_key == vendor_key,
        Invoice.invoice_date >= (
            invoice_date - pd.Timedelta(days=30)
        ),
        Invoice.invoice_date < invoice_date,
    ).scalar() or 0

    # Vendor age is the time since the vendor's first known invoice. With no
    # earlier invoice the vendor is brand new (age 0), which the model treats
    # as a risk signal.
    first_seen = db.query(
        func.min(Invoice.invoice_date)
    ).filter(
        Invoice.company_id == company_id,
        Invoice.vendor_key == vendor_key
    ).scalar()

    if first_seen:
        vendor_age_days = max(0, (invoice_date - first_seen).days)
    else:
        vendor_age_days = 0

    # Avoid division by zero.
    if average_amount and average_amount > 0:
        amount_deviation_ratio = amount / average_amount
    else:
        amount_deviation_ratio = 1.0

    return {
        "vendor_age_days": vendor_age_days,
        "vendor_invoice_count": vendor_invoice_count,
        "invoices_last_30_days": int(recent_count),
        "amount_deviation_ratio": amount_deviation_ratio,
    }


def process_invoices(db: Session, dataframe: pd.DataFrame, company_id: int):
    imported = 0
    duplicates = []
    invalid = []
    predictions = []

    seen_in_file = set()

    # Reuse the registry lookup for repeated vendors in the same file.
    vendor_checks: dict[tuple, dict] = {}

    try:
        for index, row in dataframe.iterrows():
            row_number = index + 2

            vendor_name = clean_value(row.get("vendor_name"))
            invoice_number = clean_value(row.get("invoice_number"))
            vendor_email = clean_value(row.get("vendor_email"))
            tax_number = clean_value(row.get("tax_number"))

            if not vendor_name or not invoice_number:
                invalid.append({
                    "row": row_number,
                    "reason": "Vendor name and invoice number are required."
                })
                continue

            parsed_date = pd.to_datetime(
                row.get("invoice_date"),
                errors="coerce",
            )

            if pd.isna(parsed_date):
                invalid.append({
                    "row": row_number,
                    "reason": "Invalid invoice date."
                })
                continue

            invoice_date = parsed_date.date()

            try:
                amount = float(row.get("amount"))

                if not math.isfinite(amount) or amount <= 0:
                    raise ValueError

            except (TypeError, ValueError):
                invalid.append({
                    "row": row_number,
                    "reason": "Invoice amount must be positive."
                })
                continue

            tax_value = row.get("tax_amount", 0)

            if pd.isna(tax_value):
                tax_value = 0

            try:
                tax_amount = float(tax_value)

                if not math.isfinite(tax_amount) or tax_amount < 0:
                    raise ValueError

            except (TypeError, ValueError):
                invalid.append({
                    "row": row_number,
                    "reason": "Tax amount must be non-negative."
                })
                continue

            due_date = None
            due_value = row.get("due_date")

            if not pd.isna(due_value):
                parsed_due = pd.to_datetime(
                    due_value,
                    errors="coerce",
                )

                if pd.isna(parsed_due):
                    invalid.append({
                        "row": row_number,
                        "reason": "Invalid due date."
                    })
                    continue

                due_date = parsed_due.date()

                if due_date < invoice_date:
                    invalid.append({
                        "row": row_number,
                        "reason": "Due date cannot be before invoice date."
                    })
                    continue

            vendor_key = normalise_key(vendor_name)
            invoice_number_key = normalise_key(invoice_number)

            # Check duplicates within the uploaded file.
            duplicate_key = (vendor_key, invoice_number_key)

            if duplicate_key in seen_in_file:
                duplicates.append({
                    "row": row_number,
                    "invoice_number": invoice_number,
                    "reason": "Duplicate within uploaded file.",
                })
                continue

            seen_in_file.add(duplicate_key)

            # Check duplicates in the database. The unique constraint on
            # (vendor_key, invoice_number_key) backs this up at write time.
            existing_invoice = db.query(Invoice).filter(
                Invoice.company_id == company_id,
                Invoice.vendor_key == vendor_key,
                Invoice.invoice_number_key == invoice_number_key,
            ).first()

            if existing_invoice:
                duplicates.append({
                    "row": row_number,
                    "invoice_number": invoice_number,
                    "reason": "Invoice already exists in database.",
                })
                continue

            history = get_vendor_history(
                db,
                company_id,
                vendor_key,
                invoice_date,
                amount,
            )

            payment_terms_days = (
                max((due_date - invoice_date).days, 1)
                if due_date else 30
            )

            days_until_due = payment_terms_days

            # Keep the rate inside the 0-1 range expected by the model.
            tax_rate = min(max(tax_amount / amount, 0.0), 1.0)

            is_weekend = int(invoice_date.weekday() >= 5)

            prediction_input = {
                "invoice_amount": amount,
                "tax_rate": tax_rate,
                "vendor_age_days": history["vendor_age_days"],
                "vendor_invoice_count": history["vendor_invoice_count"],
                "invoices_last_30_days": history["invoices_last_30_days"],
                "amount_deviation_ratio": history["amount_deviation_ratio"],
                "payment_terms_days": payment_terms_days,
                "days_until_due": days_until_due,
                "is_weekend": is_weekend,
            }

            feature_values = engineer_record(prediction_input)

            risk_result = predict_invoice_risk(
                feature_values,
                model_choice="logistic_regression",
            )

            # Verify the vendor against the registry. The model output is left
            # untouched; an unknown or blocked vendor becomes an extra risk
            # indicator and a verification flag on the stored prediction.
            verification_key = (
                vendor_key,
                normalise_key(tax_number) if tax_number else None,
                normalise_key(vendor_email) if vendor_email else None,
            )

            verification = vendor_checks.get(verification_key)

            if verification is None:
                verification = verify_vendor(
                    db,
                    company_id,
                    vendor_name=vendor_name,
                    tax_number=tax_number,
                    email=vendor_email,
                )
                vendor_checks[verification_key] = verification

            risk_indicators = list(risk_result["risk_indicators"])
            risk_indicators.extend(verification["indicators"])

            invoice = Invoice(
                company_id=company_id,
                vendor_name=vendor_name,
                vendor_key=vendor_key,
                vendor_email=vendor_email,
                tax_number=tax_number,
                invoice_number=invoice_number,
                invoice_number_key=invoice_number_key,
                invoice_date=invoice_date,
                due_date=due_date,
                amount=amount,
                tax_amount=tax_amount,
                status=InvoiceStatus.PENDING.value,
                is_duplicate=False,
                risk_score=risk_result["risk_probability"] / 100,
                risk_level=risk_result["risk_level"],
                prediction=risk_result["prediction"],
                model_used=risk_result["model_used"],
                risk_indicators=risk_indicators,
                is_fraud=None,
                tax_rate=tax_rate,
                vendor_age_days=int(feature_values["vendor_age_days"]),
                vendor_invoice_count=int(
                    feature_values["vendor_invoice_count"]
                ),
                invoices_last_30_days=int(
                    feature_values["invoices_last_30_days"]
                ),
                amount_deviation_ratio=float(
                    feature_values["amount_deviation_ratio"]
                ),
                payment_terms_days=int(feature_values["payment_terms_days"]),
                days_until_due=int(feature_values["days_until_due"]),
                is_weekend=bool(feature_values["is_weekend"]),
                is_new_vendor=bool(feature_values["is_new_vendor"]),
                unusual_amount_score=float(
                    feature_values["unusual_amount_score"]
                ),
                rapid_invoicing_score=float(
                    feature_values["rapid_invoicing_score"]
                ),
            )

            db.add(invoice)

            # Flush so later rows in the same file see this invoice in their
            # vendor-history features, and the unique constraint is enforced
            # immediately.
            db.flush()

            imported += 1

            predictions.append({
                "invoice_id": invoice.id,
                "vendor_name": vendor_name,
                "invoice_number": invoice_number,
                "invoice_date": invoice_date.isoformat(),
                "due_date": due_date.isoformat() if due_date else None,
                "amount": amount,
                "tax_amount": tax_amount,
                "prediction": risk_result["prediction"],
                "risk_probability": risk_result["risk_probability"],
                "risk_score": round(
                    risk_result["risk_probability"] / 100, 4
                ),
                "risk_level": risk_result["risk_level"],
                "risk_indicators": risk_indicators,
                "model_used": risk_result["model_used"],
                "vendor_registered": verification["registered"],
                "vendor_status": verification["status"],
                "vendor_matched_on": verification["matched_on"],
            })

        db.commit()

    except Exception:
        db.rollback()
        raise

    high_risk_count = sum(
        1 for item in predictions
        if item["risk_level"] == "High"
    )

    medium_risk_count = sum(
        1 for item in predictions
        if item["risk_level"] == "Medium"
    )

    low_risk_count = sum(
        1 for item in predictions
        if item["risk_level"] == "Low"
    )

    return {
        "total_records": len(dataframe),
        "imported": imported,
        "duplicates_count": len(duplicates),
        "invalid_count": len(invalid),
        "high_risk_count": high_risk_count,
        "medium_risk_count": medium_risk_count,
        "low_risk_count": low_risk_count,
        "registered_vendor_count": sum(
            1 for item in predictions if item["vendor_registered"]
        ),
        "unregistered_vendor_count": sum(
            1 for item in predictions if not item["vendor_registered"]
        ),
        "duplicates": duplicates,
        "invalid_records": invalid,
        "predictions": predictions,
    }
