
from sqlalchemy import (
    Integer,
    ForeignKey,
    String,
    Text,
    DateTime
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.connection import Base


class AuditReview(Base):
    """A company's decision on one of its invoices.

    The company account is the reviewer: the platform is offered to companies,
    so a review records the accountable tenant rather than an individual user.
    """

    __tablename__ = "audit_reviews"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    invoice_id: Mapped[int] = mapped_column(
        ForeignKey("invoices.id"),
        nullable=False
    )

    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    decision: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    comments: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    reviewed_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    invoice = relationship(
        "Invoice",
        back_populates="reviews"
    )

    company = relationship(
        "Company",
        back_populates="reviews"
    )
