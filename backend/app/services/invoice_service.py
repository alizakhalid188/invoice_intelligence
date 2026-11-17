
import math
import pandas as pd

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Vendor, Invoice


def clean_value(value):
    """Convert empty or missing spreadsheet values to None."""

    if pd.isna(value):
        return None

    value = str(value).strip()

    if not value:
        return None

    return value


def process_invoices(db: Session, dataframe: pd.DataFrame):
    imported = 0
    duplicates = []
    invalid = []

    # Detect duplicates within the uploaded file too
    seen_in_file = set()

    try:
        for index, row in dataframe.iterrows():

            row_number = index + 2

            vendor_name = clean_value(row.get("vendor_name"))
            invoice_number = clean_value(row.get("invoice_number"))

            # Required field validation
            if not vendor_name or not invoice_number:
                invalid.append({
                    "row": row_number,
                    "reason": "Vendor name and invoice number are required."
                })
                continue

            # Validate invoice date
            invoice_date = pd.to_datetime(
                row.get("invoice_date"),
                errors="coerce"
            )

            if pd.isna(invoice_date):
                invalid.append({
                    "row": row_number,
                    "reason": "Invalid or missing invoice date."
                })
                continue

            # Validate amount
            try:
                amount = float(row.get("amount"))

                if not math.isfinite(amount) or amount <= 0:
                    raise ValueError

            except (TypeError, ValueError):
                invalid.append({
                    "row": row_number,
                    "reason": "Invoice amount must be a positive number."
                })
                continue

            # Validate optional tax amount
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
                    "reason": "Tax amount must be a non-negative number."
                })
                continue

            # Validate optional due date
            due_date = None
            due_value = row.get("due_date")

            if not pd.isna(due_value):
                parsed_due_date = pd.to_datetime(
                    due_value,
                    errors="coerce"
                )

                if pd.isna(parsed_due_date):
                    invalid.append({
                        "row": row_number,
                        "reason": "Invalid due date."
                    })
                    continue

                due_date = parsed_due_date.date()

            invoice_date = invoice_date.date()

            if due_date and due_date < invoice_date:
                invalid.append({
                    "row": row_number,
                    "reason": "Due date cannot be before invoice date."
                })
                continue

            # Find existing vendor
            vendor = db.query(Vendor).filter(
                func.lower(Vendor.vendor_name) == vendor_name.lower()
            ).first()

            if not vendor:
                vendor = Vendor(
                    vendor_name=vendor_name,
                    email=clean_value(row.get("vendor_email")),
                    tax_number=clean_value(row.get("tax_number"))
                )

                db.add(vendor)
                db.flush()

            # Normalize invoice number for comparison
            normalized_number = invoice_number.casefold()

            duplicate_key = (
                vendor.id,
                normalized_number
            )

            # Check duplicates in current file
            if duplicate_key in seen_in_file:
                duplicates.append({
                    "row": row_number,
                    "invoice_number": invoice_number,
                    "reason": "Duplicate invoice within uploaded file."
                })
                continue

            seen_in_file.add(duplicate_key)

            # Check existing database invoices
            existing_invoice = db.query(Invoice).filter(
                Invoice.vendor_id == vendor.id,
                func.lower(Invoice.invoice_number) == normalized_number
            ).first()

            if existing_invoice:
                duplicates.append({
                    "row": row_number,
                    "invoice_number": invoice_number,
                    "reason": "Invoice already exists in database."
                })
                continue

            # Create invoice
            invoice = Invoice(
                vendor_id=vendor.id,
                invoice_number=invoice_number,
                invoice_date=invoice_date,
                due_date=due_date,
                amount=amount,
                tax_amount=tax_amount,
                status="pending",
                is_duplicate=False
            )

            db.add(invoice)
            imported += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "total_records": len(dataframe),
        "imported": imported,
        "duplicates_count": len(duplicates),
        "invalid_count": len(invalid),
        "duplicates": duplicates,
        "invalid_records": invalid
    }
