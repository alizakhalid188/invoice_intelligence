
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

    reviewer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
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

    reviewer = relationship(
        "User",
        back_populates="reviews"
    )
