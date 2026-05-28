import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class EstimateStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVE_READY = "approve_ready"
    ESCALATED = "escalated"
    APPROVED = "approved"
    REJECTED = "rejected"


class AdvisorAction(str, enum.Enum):
    APPROVE = "approve"
    REJECT = "reject"
    EDIT = "edit"


class DraftEstimate(Base):
    __tablename__ = "draft_estimates"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    repair_order_id: Mapped[int] = mapped_column(
        ForeignKey("repair_orders.id", ondelete="CASCADE"),
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(64),
        default=EstimateStatus.DRAFT.value,
    )
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    escalation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_raw_output: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_labor: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    total_parts: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    repair_order: Mapped["RepairOrder"] = relationship(back_populates="draft_estimates")  # noqa: F821
    line_items: Mapped[list["EstimateLineItem"]] = relationship(
        back_populates="estimate",
        cascade="all, delete-orphan",
    )
    advisor_reviews: Mapped[list["AdvisorReview"]] = relationship(
        back_populates="estimate",
        cascade="all, delete-orphan",
    )


class EstimateLineItem(Base):
    __tablename__ = "estimate_line_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    estimate_id: Mapped[int] = mapped_column(
        ForeignKey("draft_estimates.id", ondelete="CASCADE"),
        index=True,
    )
    description: Mapped[str] = mapped_column(Text)
    labor_hours: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("0"))
    labor_rate: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("125"))
    parts_cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    line_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))

    estimate: Mapped["DraftEstimate"] = relationship(back_populates="line_items")


class AdvisorReview(Base):
    __tablename__ = "advisor_reviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    estimate_id: Mapped[int] = mapped_column(
        ForeignKey("draft_estimates.id", ondelete="CASCADE"),
        index=True,
    )
    advisor_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    action: Mapped[str] = mapped_column(String(32))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    estimate: Mapped["DraftEstimate"] = relationship(back_populates="advisor_reviews")
