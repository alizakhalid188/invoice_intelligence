from datetime import datetime
from enum import Enum

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.connection import Base


class VendorStatus(str, Enum):
    """Lifecycle state of a vendor in the registry.

    Only ``ACTIVE`` vendors are trusted for invoice verification. ``INACTIVE``
    and ``BLOCKED`` vendors still match an invoice (so the model knows the
    vendor exists) but add a warning indicator.
    """

    ACTIVE = "active"
    INACTIVE = "inactive"
    BLOCKED = "blocked"


class Vendor(Base):
    """A vendor registered for invoice verification.

    Invoices carry their own denormalised vendor identity (see
    :class:`app.models.invoice.Invoice`). This table is the source of truth for
    *which vendors are known*, so the scoring pipeline can flag invoices from
    suppliers that were never registered.

    ``vendor_key`` is the normalised (trimmed, case-folded) vendor name and is
    unique, which keeps lookups indexable and makes registration
    case-insensitive.
    """

    __tablename__ = "vendors"

    __table_args__ = (
        # Vendor names are unique per company, not globally: two companies can
        # each keep their own record for the same supplier.
        UniqueConstraint(
            "company_id",
            "vendor_key",
            name="uq_vendors_company_vendor_key",
        ),
        Index("ix_vendors_company_name", "company_id", "vendor_name"),
        Index("ix_vendors_company_tax", "company_id", "tax_number"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    vendor_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    vendor_key: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    email: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    tax_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default=VendorStatus.ACTIVE.value,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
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

    company = relationship(
        "Company",
        back_populates="vendors",
    )
