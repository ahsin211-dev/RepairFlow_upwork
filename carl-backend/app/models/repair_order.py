import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.estimate import DraftEstimate


class RepairOrderStatus(str, enum.Enum):
    NEEDS_ESTIMATE = "needs_estimate"
    ESTIMATE_IN_PROGRESS = "estimate_in_progress"
    PENDING_ADVISOR_REVIEW = "pending_advisor_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class RepairOrder(Base):
    __tablename__ = "repair_orders"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    external_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    shopware_status: Mapped[str] = mapped_column(String(64))
    status: Mapped[RepairOrderStatus] = mapped_column(
        Enum(RepairOrderStatus),
        default=RepairOrderStatus.NEEDS_ESTIMATE,
    )
    customer_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    customer_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    customer_phone: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    advisor_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    inspection_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    vehicle: Mapped[Optional["Vehicle"]] = relationship(
        back_populates="repair_order", uselist=False, cascade="all, delete-orphan"
    )
    technician_findings: Mapped[list["TechnicianFinding"]] = relationship(
        back_populates="repair_order", cascade="all, delete-orphan"
    )
    draft_estimates: Mapped[list["DraftEstimate"]] = relationship(
        back_populates="repair_order", cascade="all, delete-orphan"
    )


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    repair_order_id: Mapped[int] = mapped_column(
        ForeignKey("repair_orders.id", ondelete="CASCADE"), unique=True
    )
    vin: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    year: Mapped[Optional[int]] = mapped_column(nullable=True)
    make: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    model: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    mileage: Mapped[Optional[int]] = mapped_column(nullable=True)
    license_plate: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    repair_order: Mapped["RepairOrder"] = relationship(back_populates="vehicle")


class TechnicianFinding(Base):
    __tablename__ = "technician_findings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    repair_order_id: Mapped[int] = mapped_column(
        ForeignKey("repair_orders.id", ondelete="CASCADE"), index=True
    )
    category: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    description: Mapped[str] = mapped_column(Text)
    severity: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    repair_order: Mapped["RepairOrder"] = relationship(
        back_populates="technician_findings"
    )


class HistoricalJob(Base):
    __tablename__ = "historical_jobs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    external_ro_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    vehicle_make: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    vehicle_model: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    vehicle_year: Mapped[Optional[int]] = mapped_column(nullable=True)
    job_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    description: Mapped[str] = mapped_column(Text)
    labor_hours: Mapped[Optional[float]] = mapped_column(nullable=True)
    parts_cost: Mapped[Optional[float]] = mapped_column(nullable=True)
    labor_cost: Mapped[Optional[float]] = mapped_column(nullable=True)
    is_canned_job: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
