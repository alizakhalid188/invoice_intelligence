from sqlalchemy import (
    String, Integer, ForeignKey,
    Date, DateTime, Numeric, Boolean
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from sqlalchemy import Float

from app.database.connection import Base


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    vendor_id: Mapped[int] = mapped_column(
        ForeignKey("vendors.id"),
        nullable=False
    )

    invoice_number: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    invoice_date: Mapped[Date] = mapped_column(
        Date,
        nullable=False
    )

    due_date: Mapped[Date | None] = mapped_column(
        Date,
        nullable=True
    )

    amount: Mapped[float] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    tax_amount: Mapped[float] = mapped_column(
        Numeric(12, 2),
        default=0
    )

    risk_score: Mapped[float | None] = mapped_column(
        Float,
         nullable=True
    )

    is_duplicate: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending"
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    vendor = relationship(
        "Vendor",
        back_populates="invoices"
    )

    reviews = relationship(
        "AuditReview",
        back_populates="invoice"
    )