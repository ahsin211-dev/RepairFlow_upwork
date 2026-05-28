import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RepairOrderStatus(str, enum.Enum):
    NEEDS_ESTIMATE = "needs_estimate"
    ESTIMATE_DRAFT = "estimate_draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class RepairOrder(Base):
    __tablename__ = "repair_orders"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    external_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(64), default=RepairOrderStatus.NEEDS_ESTIMATE.value)
    customer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    customer_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    customer_phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    shopware_status: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    vehicle: Mapped["Vehicle | None"] = relationship(
        back_populates="repair_order",
        uselist=False,
        cascade="all, delete-orphan",
    )
    technician_findings: Mapped[list["TechnicianFinding"]] = relationship(
        back_populates="repair_order",
        cascade="all, delete-orphan",
    )
    draft_estimates: Mapped[list["DraftEstimate"]] = relationship(  # noqa: F821
        back_populates="repair_order",
        cascade="all, delete-orphan",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(  # noqa: F821
        back_populates="repair_order",
        cascade="all, delete-orphan",
    )


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    repair_order_id: Mapped[int] = mapped_column(
        ForeignKey("repair_orders.id", ondelete="CASCADE"),
        unique=True,
    )
    vin: Mapped[str | None] = mapped_column(String(32), nullable=True)
    year: Mapped[int | None] = mapped_column(nullable=True)
    make: Mapped[str | None] = mapped_column(String(64), nullable=True)
    model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mileage: Mapped[int | None] = mapped_column(nullable=True)

    repair_order: Mapped["RepairOrder"] = relationship(back_populates="vehicle")


class TechnicianFinding(Base):
    __tablename__ = "technician_findings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    repair_order_id: Mapped[int] = mapped_column(
        ForeignKey("repair_orders.id", ondelete="CASCADE"),
        index=True,
    )
    note_type: Mapped[str] = mapped_column(String(64), default="inspection")
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    repair_order: Mapped["RepairOrder"] = relationship(
        back_populates="technician_findings",
    )


class HistoricalJob(Base):
    """Prior RO patterns and canned jobs for estimate matching."""

    __tablename__ = "historical_jobs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    canned_job_code: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(128), nullable=True)
    labor_hours: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("0"))
    parts_cost: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"))
    source_ro_external_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

