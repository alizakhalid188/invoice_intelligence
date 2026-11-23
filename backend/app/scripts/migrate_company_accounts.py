"""Migrate a user-based database to the company-account schema.

Previous versions of the platform authenticated individual ``users`` and kept
invoices, vendors and audit reviews in a single global pool. This release makes
the company the account (and the tenant boundary), so an existing database must
be upgraded once:

* one ``Company`` account is created for every legacy user, reusing the same
  email and password hash so sign-in keeps working;
* legacy invoices and vendors are assigned to the first company, because the
  old schema did not record which user owned them;
* legacy audit reviews are reassigned to the company of their reviewer.

Run it once before starting the API against an existing database:

    python -m app.scripts.migrate_company_accounts

A fresh database needs no migration: ``Base.metadata.create_all`` creates the
company schema on startup.
"""

from __future__ import annotations

import json
import re

from datetime import datetime

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (register models before create_all)
from app.database.connection import Base, SessionLocal, engine
from app.models import AuditReview, Company, CompanyStatus, Invoice, Vendor


LEGACY_TABLES = ("audit_reviews", "vendors", "invoices", "users")


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "company"


def _read_rows(connection, table: str) -> list[dict]:
    return [
        dict(row)
        for row in connection.execute(
            text(f"SELECT * FROM {table}")
        ).mappings()
    ]


def _column_names(table: str) -> set[str]:
    return {column["name"] for column in inspect(engine).get_columns(table)}


def _rename_tables() -> None:
    dialect = engine.dialect.name

    with engine.begin() as connection:
        if dialect == "mysql":
            connection.execute(text("SET FOREIGN_KEY_CHECKS=0"))
            for table in LEGACY_TABLES:
                connection.execute(
                    text(f"RENAME TABLE {table} TO {table}_legacy")
                )
            connection.execute(text("SET FOREIGN_KEY_CHECKS=1"))
        else:
            connection.execute(text("PRAGMA foreign_keys=OFF"))
            for table in LEGACY_TABLES:
                connection.execute(
                    text(f"ALTER TABLE {table} RENAME TO {table}_legacy")
                )
            connection.execute(text("PRAGMA foreign_keys=ON"))


def _drop_legacy_tables() -> None:
    dialect = engine.dialect.name

    with engine.begin() as connection:
        if dialect == "mysql":
            connection.execute(text("SET FOREIGN_KEY_CHECKS=0"))
            for table in LEGACY_TABLES:
                connection.execute(
                    text(f"DROP TABLE IF EXISTS {table}_legacy")
                )
            connection.execute(text("SET FOREIGN_KEY_CHECKS=1"))
        else:
            for table in LEGACY_TABLES:
                connection.execute(
                    text(f"DROP TABLE IF EXISTS {table}_legacy")
                )


def _build_companies(users: list[dict]) -> tuple[list[Company], dict]:
    companies: list[Company] = []
    user_company_index: dict = {}
    slugs: set[str] = set()
    emails: set[str] = set()

    for user in users:
        email = str(user.get("email") or "").strip().lower()

        if not email or email in emails:
            continue

        name = str(user.get("name") or "Imported company").strip()

        base_slug = _slugify(name)
        slug = base_slug
        suffix = 2

        while slug in slugs:
            slug = f"{base_slug}-{suffix}"
            suffix += 1

        slugs.add(slug)
        emails.add(email)
        user_company_index[user["id"]] = len(companies)

        companies.append(
            Company(
                company_name=name,
                slug=slug,
                contact_name=name,
                email=email,
                password_hash=user["password_hash"],
                status=CompanyStatus.ACTIVE.value,
                onboarded_at=user.get("created_at") or datetime.utcnow(),
                created_at=user.get("created_at") or datetime.utcnow(),
                updated_at=user.get("created_at") or datetime.utcnow(),
            )
        )

    return companies, user_company_index


def _clean_row(row: dict, allowed: set[str]) -> dict:
    cleaned = {key: value for key, value in row.items() if key in allowed}

    indicators = cleaned.get("risk_indicators")

    if isinstance(indicators, str):
        try:
            cleaned["risk_indicators"] = json.loads(indicators)
        except json.JSONDecodeError:
            cleaned["risk_indicators"] = None

    return cleaned


def migrate() -> int:
    tables = set(inspect(engine).get_table_names())

    if "invoices" not in tables:
        Base.metadata.create_all(bind=engine)
        print("No existing invoices table; created the company schema.")
        return 0

    invoice_columns = _column_names("invoices")

    if "company_id" in invoice_columns:
        print("Schema is already company-aware. Nothing to migrate.")
        return 0

    if "vendor_name" not in invoice_columns:
        raise RuntimeError(
            "This database uses an older invoices schema. Migrate it to the "
            "single-invoice schema first, then rerun this script."
        )

    with engine.connect() as connection:
        users = _read_rows(connection, "users") if "users" in tables else []
        invoices = _read_rows(connection, "invoices")
        vendors = _read_rows(connection, "vendors") if "vendors" in tables else []
        reviews = (
            _read_rows(connection, "audit_reviews")
            if "audit_reviews" in tables
            else []
        )

    if not users:
        raise RuntimeError(
            "No legacy users found. Create a company through the onboarding "
            "form first, then rerun this script to assign the existing data."
        )

    companies, user_to_company_index = _build_companies(users)

    if not companies:
        raise RuntimeError("No legacy user could be converted to a company.")

    # Legacy reviewer_id -> company index. Global data belongs to the first
    # company because the old schema did not record an owner on invoices or
    # vendors.
    print(
        f"Found {len(users)} users, {len(invoices)} invoices, "
        f"{len(vendors)} vendors and {len(reviews)} audit reviews."
    )

    _rename_tables()
    Base.metadata.create_all(bind=engine)

    session: Session = SessionLocal()

    try:
        session.add_all(companies)
        session.flush()

        company_ids = [company.id for company in companies]
        default_company_id = company_ids[0]

        invoice_fields = set(Invoice.__table__.columns.keys()) - {"company_id"}

        for row in invoices:
            session.add(
                Invoice(
                    **_clean_row(row, invoice_fields),
                    company_id=default_company_id,
                )
            )

        vendor_fields = set(Vendor.__table__.columns.keys()) - {"company_id"}

        for row in vendors:
            session.add(
                Vendor(
                    **_clean_row(row, vendor_fields),
                    company_id=default_company_id,
                )
            )

        review_fields = (
            set(AuditReview.__table__.columns.keys()) - {"company_id"}
        )

        for row in reviews:
            company_index = user_to_company_index.get(row.get("reviewer_id"), 0)

            if company_index >= len(company_ids):
                company_index = 0

            session.add(
                AuditReview(
                    **_clean_row(row, review_fields),
                    company_id=company_ids[company_index],
                )
            )

        session.commit()
    except Exception:
        session.rollback()
        print(
            "Migration failed while copying rows. The original data is still "
            "available in the '*_legacy' tables."
        )
        raise
    finally:
        session.close()

    _drop_legacy_tables()

    print(
        f"Migration complete: {len(companies)} company accounts and "
        f"{len(invoices)} invoices copied to the company schema."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(migrate())
