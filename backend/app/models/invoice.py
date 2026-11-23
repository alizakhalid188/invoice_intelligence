from datetime import date, datetime
from enum import Enum

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.connection import Base


class RiskLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class InvoiceStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    FLAGGED = "flagged"
    REJECTED = "rejected"


class Invoice(Base):
    """Single denormalised invoice entity.

    Every field needed to ingest, score, explain and audit an invoice lives on
    this one table: vendor identity, invoice attributes, the engineered model
    features and the model output. A separate vendor-history table forced a join
    on every scoring and dashboard query, while vendor identity is really an
    attribute of the invoice for this workload. (The ``vendors`` registry is a
    separate concern: it records which suppliers are approved for
    verification, not invoice history.)

    Scalability notes:

    * ``vendor_key`` / ``invoice_number_key`` are normalised lookup columns so
      deduplication is case-insensitive and indexable.
    * The unique constraint stops duplicate invoices at the database level,
      even if two uploads race each other.
    * Composite indexes cover the two hot paths: vendor history
      (``vendor_key`` + ``invoice_date``) and the dashboard
      (``status`` + ``invoice_date``).
    """

    __tablename__ = "invoices"

    __table_args__ = (
        # Duplicate detection is tenant-scoped: two companies may legitimately
        # hold invoices with the same number from the same vendor.
        UniqueConstraint(
            "company_id",
            "vendor_key",
            "invoice_number_key",
            name="uq_invoices_company_vendor_number",
        ),
        Index(
            "ix_invoices_company_vendor_date",
            "company_id",
            "vendor_key",
            "invoice_date",
        ),
        Index(
            "ix_invoices_company_status_date",
            "company_id",
            "status",
            "invoice_date",
        ),
        Index(
            "ix_invoices_company_risk_date",
            "company_id",
            "risk_level",
            "invoice_date",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    # Tenant boundary. Every invoice belongs to exactly one company account.
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ------------------------------------------------------------------
    # Vendor identity (denormalised onto the invoice)
    # ------------------------------------------------------------------
    vendor_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True,
    )

    vendor_key: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    vendor_email: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    tax_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    # ------------------------------------------------------------------
    # Invoice core
    # ------------------------------------------------------------------
    invoice_number: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    invoice_number_key: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    invoice_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    due_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    amount: Mapped[float] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    tax_amount: Mapped[float] = mapped_column(
        Numeric(14, 2),
        default=0,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default=InvoiceStatus.PENDING.value,
    )

    is_duplicate: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # ------------------------------------------------------------------
    # Model output
    # ------------------------------------------------------------------
    risk_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        index=True,
    )

    risk_level: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )

    prediction: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    model_used: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    risk_indicators: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True,
    )

    # Ground-truth label when the invoice comes from a labelled dataset.
    # Null for invoices uploaded by a company, because no ground truth exists.
    is_fraud: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    # ------------------------------------------------------------------
    # Engineered model features (stored so each invoice is self-describing
    # and can be re-scored or audited without recomputing history).
    # ------------------------------------------------------------------
    tax_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    vendor_age_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    vendor_invoice_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    invoices_last_30_days: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    amount_deviation_ratio: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )
    payment_terms_days: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    days_until_due: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_weekend: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    is_new_vendor: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    unusual_amount_score: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )
    rapid_invoicing_score: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    company = relationship(
        "Company",
        back_populates="invoices",
    )

    reviews = relationship(
        "AuditReview",
        back_populates="invoice",
    )
