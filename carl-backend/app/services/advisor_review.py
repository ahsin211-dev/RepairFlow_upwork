"""Advisor approve / reject / edit workflow."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.estimate import AdvisorAction, AdvisorReview, DraftEstimate, EstimateLineItem, EstimateStatus
from app.models.repair_order import RepairOrder, RepairOrderStatus
from app.schemas.estimate import EstimateEditRequest, EstimateRejectRequest
from app.services.audit_service import log_event


class AdvisorReviewService:
    def get_estimate(self, db: Session, estimate_id: int) -> DraftEstimate | None:
        return db.scalar(
            select(DraftEstimate)
            .where(DraftEstimate.id == estimate_id)
            .options(selectinload(DraftEstimate.line_items))
        )

    def approve(
        self,
        db: Session,
        estimate_id: int,
        *,
        advisor_email: str | None = None,
        notes: str | None = None,
    ) -> DraftEstimate:
        estimate = self._require_estimate(db, estimate_id)
        before = self._snapshot(estimate)

        estimate.status = EstimateStatus.APPROVED.value
        ro = db.get(RepairOrder, estimate.repair_order_id)
        if ro:
            ro.status = RepairOrderStatus.APPROVED.value

        db.add(
            AdvisorReview(
                estimate_id=estimate.id,
                advisor_email=advisor_email,
                action=AdvisorAction.APPROVE.value,
                notes=notes,
            )
        )
        log_event(
            db,
            repair_order_id=estimate.repair_order_id,
            estimate_id=estimate.id,
            event_type="estimate_approved",
            actor="human",
            payload={"before": before, "after": self._snapshot(estimate), "notes": notes},
        )
        db.commit()
        db.refresh(estimate)
        return estimate

    def reject(
        self,
        db: Session,
        estimate_id: int,
        body: EstimateRejectRequest,
    ) -> DraftEstimate:
        estimate = self._require_estimate(db, estimate_id)
        before = self._snapshot(estimate)

        estimate.status = EstimateStatus.REJECTED.value
        ro = db.get(RepairOrder, estimate.repair_order_id)
        if ro:
            ro.status = RepairOrderStatus.REJECTED.value

        db.add(
            AdvisorReview(
                estimate_id=estimate.id,
                advisor_email=body.advisor_email,
                action=AdvisorAction.REJECT.value,
                notes=body.notes,
            )
        )
        log_event(
            db,
            repair_order_id=estimate.repair_order_id,
            estimate_id=estimate.id,
            event_type="estimate_rejected",
            actor="human",
            payload={"before": before, "after": self._snapshot(estimate), "notes": body.notes},
        )
        db.commit()
        db.refresh(estimate)
        return estimate

    def edit(
        self,
        db: Session,
        estimate_id: int,
        body: EstimateEditRequest,
    ) -> DraftEstimate:
        estimate = self._require_estimate(db, estimate_id)
        before = self._snapshot(estimate)

        for existing in list(estimate.line_items):
            db.delete(existing)
        db.flush()

        labor_total = Decimal("0")
        parts_total = Decimal("0")
        for item in body.line_items:
            line_labor = item.labor_hours * item.labor_rate
            line_total = line_labor + item.parts_cost
            labor_total += line_labor
            parts_total += item.parts_cost
            db.add(
                EstimateLineItem(
                    estimate_id=estimate.id,
                    description=item.description,
                    labor_hours=item.labor_hours,
                    labor_rate=item.labor_rate,
                    parts_cost=item.parts_cost,
                    line_total=line_total,
                )
            )

        estimate.total_labor = labor_total
        estimate.total_parts = parts_total
        estimate.total_amount = labor_total + parts_total
        estimate.status = EstimateStatus.PENDING_REVIEW.value

        db.add(
            AdvisorReview(
                estimate_id=estimate.id,
                advisor_email=body.advisor_email,
                action=AdvisorAction.EDIT.value,
                notes=body.notes,
            )
        )
        log_event(
            db,
            repair_order_id=estimate.repair_order_id,
            estimate_id=estimate.id,
            event_type="estimate_edited",
            actor="human",
            payload={
                "before": before,
                "after": self._snapshot(estimate),
                "notes": body.notes,
                "line_items": [li.model_dump(mode="json") for li in body.line_items],
            },
        )
        db.commit()
        db.refresh(estimate)
        return estimate

    def _require_estimate(self, db: Session, estimate_id: int) -> DraftEstimate:
        estimate = self.get_estimate(db, estimate_id)
        if not estimate:
            raise ValueError(f"Estimate {estimate_id} not found")
        return estimate

    @staticmethod
    def _snapshot(estimate: DraftEstimate) -> dict:
        return {
            "status": estimate.status,
            "total_labor": str(estimate.total_labor),
            "total_parts": str(estimate.total_parts),
            "total_amount": str(estimate.total_amount),
            "line_items": [
                {
                    "description": li.description,
                    "labor_hours": str(li.labor_hours),
                    "parts_cost": str(li.parts_cost),
                    "line_total": str(li.line_total),
                }
                for li in estimate.line_items
            ],
        }
