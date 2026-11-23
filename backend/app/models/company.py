from datetime import datetime
from enum import Enum

from sqlalchemy import (
    DateTime,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.connection import Base


class CompanyStatus(str, Enum):
    """Lifecycle state of a company account.

    Companies onboard themselves, so a new account is ``ACTIVE`` immediately.
    ``SUSPENDED`` lets an operator lock an account without deleting its data.
    """

    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"


class Company(Base):
    """A company account and the tenant boundary for all platform data.

    The platform is sold to companies, not individuals, so a company is the
    authenticated principal: it has the login credentials and owns its own
    invoices, vendor registry and audit reviews. Every tenant-owned table
    carries a ``company_id`` foreign key to this table, which keeps queries
    isolated by design instead of relying on application-level filters alone.

    ``slug`` is a URL-friendly, unique identifier generated from the company
    name. ``email`` is stored lower-cased and is unique, so it can be used as
    the sign-in identifier.
    """

    __tablename__ = "companies"

    __table_args__ = (
        UniqueConstraint("email", name="uq_companies_email"),
        UniqueConstraint("slug", name="uq_companies_slug"),
        Index("ix_companies_name", "company_name"),
        Index("ix_companies_status", "status"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    # ------------------------------------------------------------------
    # Company profile (captured during onboarding)
    # ------------------------------------------------------------------
    company_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    slug: Mapped[str] = mapped_column(
        String(180),
        nullable=False,
    )

    industry: Mapped[str | None] = mapped_column(
        String(80),
        nullable=True,
    )

    website: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )

    registration_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    tax_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    country: Mapped[str | None] = mapped_column(
        String(80),
        nullable=True,
    )

    address: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    monthly_invoice_volume: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True,
    )

    # ------------------------------------------------------------------
    # Account owner / login
    # ------------------------------------------------------------------
    contact_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    phone: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True,
    )

    email: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default=CompanyStatus.ACTIVE.value,
        nullable=False,
    )

    onboarded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # ------------------------------------------------------------------
    # Tenant-owned records
    # ------------------------------------------------------------------
    invoices = relationship(
        "Invoice",
        back_populates="company",
        cascade="all, delete-orphan",
    )

    vendors = relationship(
        "Vendor",
        back_populates="company",
        cascade="all, delete-orphan",
    )

    reviews = relationship(
        "AuditReview",
        back_populates="company",
        cascade="all, delete-orphan",
    )
