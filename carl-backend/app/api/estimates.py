import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models.estimate import (
    AdvisorReview,
    AdvisorReviewAction,
    DraftEstimate,
    EstimateLineItem,
    EstimateStatus,
)
from app.models.repair_order import RepairOrder, RepairOrderStatus
from app.schemas.estimate import (
    EstimateEditRequest,
    EstimateGenerateResponse,
    EstimateRead,
    EstimateRejectRequest,
)
from app.services.audit_service import log_event
from app.services.estimate_generator import generate_draft_estimate
from app.services.gmail_router import GmailRouter

router = APIRouter(prefix="/estimates", tags=["estimates"])


def _get_estimate(db: Session, estimate_id: int) -> DraftEstimate:
    estimate = db.scalar(
        select(DraftEstimate)
        .where(DraftEstimate.id == estimate_id)
        .options(selectinload(DraftEstimate.line_items))
    )
    if not estimate:
        raise HTTPException(status_code=404, detail="Estimate not found")
    return estimate


@router.post(
    "/generate/{ro_id}",
    response_model=EstimateGenerateResponse,
    summary="Generate draft estimate",
    description=(
        "Runs historical job matching, calls OpenAI (or mock) to build line items, "
        "scores confidence, and routes to advisor review. Writes an audit log entry."
    ),
    responses={
        404: {"description": "Repair order not found"},
    },
)
async def generate_estimate(
    ro_id: int, db: Session = Depends(get_db)
) -> EstimateGenerateResponse:
    ro = db.scalar(
        select(RepairOrder)
        .where(RepairOrder.id == ro_id)
        .options(
            selectinload(RepairOrder.vehicle),
            selectinload(RepairOrder.technician_findings),
        )
    )
    if not ro:
        raise HTTPException(status_code=404, detail="Repair order not found")

    estimate = await generate_draft_estimate(db, ro)

    gmail = GmailRouter()
    await gmail.notify_advisor_for_review(ro, estimate)

    return EstimateGenerateResponse(
        estimate_id=estimate.id,
        repair_order_id=ro.id,
        confidence_score=estimate.confidence_score or 0.0,
        approve_ready=estimate.approve_ready,
        escalation_reason=estimate.escalation_reason,
    )


@router.get(
    "/{estimate_id}",
    response_model=EstimateRead,
    summary="Get estimate by ID",
    description="Returns draft estimate with line items, confidence, and escalation reason.",
    responses={404: {"description": "Estimate not found"}},
)
def get_estimate(estimate_id: int, db: Session = Depends(get_db)) -> EstimateRead:
    estimate = _get_estimate(db, estimate_id)
    return EstimateRead.model_validate(estimate)


@router.post(
    "/{estimate_id}/approve",
    response_model=EstimateRead,
    summary="Advisor approve estimate",
    description="Marks estimate and repair order as approved. Records advisor review and audit log.",
    responses={404: {"description": "Estimate not found"}},
)
def approve_estimate(
    estimate_id: int,
    reviewer_id: int | None = Query(None, description="Internal user ID of approving advisor"),
    db: Session = Depends(get_db),
) -> EstimateRead:
    estimate = _get_estimate(db, estimate_id)
    before = EstimateRead.model_validate(estimate).model_dump()

    estimate.status = EstimateStatus.APPROVED
    ro = db.get(RepairOrder, estimate.repair_order_id)
    if ro:
        ro.status = RepairOrderStatus.APPROVED

    db.add(
        AdvisorReview(
            estimate_id=estimate.id,
            reviewer_id=reviewer_id,
            action=AdvisorReviewAction.APPROVED,
        )
    )

    log_event(
        db,
        event_type="estimate_approved",
        actor_type="advisor",
        actor_id=str(reviewer_id) if reviewer_id else None,
        repair_order_id=estimate.repair_order_id,
        estimate_id=estimate.id,
        payload_before=before,
        payload_after={"status": EstimateStatus.APPROVED.value},
    )
    db.commit()
    db.refresh(estimate)
    return EstimateRead.model_validate(estimate)


@router.post(
    "/{estimate_id}/reject",
    response_model=EstimateRead,
    summary="Advisor reject estimate",
    description="Marks estimate and repair order as rejected with optional notes.",
    responses={404: {"description": "Estimate not found"}},
)
def reject_estimate(
    estimate_id: int,
    body: EstimateRejectRequest,
    db: Session = Depends(get_db),
) -> EstimateRead:
    estimate = _get_estimate(db, estimate_id)
    before = EstimateRead.model_validate(estimate).model_dump()

    estimate.status = EstimateStatus.REJECTED
    ro = db.get(RepairOrder, estimate.repair_order_id)
    if ro:
        ro.status = RepairOrderStatus.REJECTED

    db.add(
        AdvisorReview(
            estimate_id=estimate.id,
            reviewer_id=body.reviewer_id,
            action=AdvisorReviewAction.REJECTED,
            notes=body.notes,
        )
    )

    log_event(
        db,
        event_type="estimate_rejected",
        actor_type="advisor",
        actor_id=str(body.reviewer_id) if body.reviewer_id else None,
        repair_order_id=estimate.repair_order_id,
        estimate_id=estimate.id,
        payload_before=before,
        payload_after={"status": EstimateStatus.REJECTED.value, "notes": body.notes},
    )
    db.commit()
    db.refresh(estimate)
    return EstimateRead.model_validate(estimate)


@router.post(
    "/{estimate_id}/edit",
    response_model=EstimateRead,
    summary="Advisor edit estimate",
    description=(
        "Replaces line items with advisor-edited values, recalculates totals, "
        "and logs before/after payloads to the audit trail."
    ),
    responses={404: {"description": "Estimate not found"}},
)
def edit_estimate(
    estimate_id: int,
    body: EstimateEditRequest,
    db: Session = Depends(get_db),
) -> EstimateRead:
    estimate = _get_estimate(db, estimate_id)
    before = EstimateRead.model_validate(estimate).model_dump()

    for existing in list(estimate.line_items):
        db.delete(existing)

    total_labor = 0.0
    total_parts = 0.0
    for idx, item in enumerate(body.line_items):
        total_price = item.total_price
        if total_price is None:
            total_price = item.quantity * item.unit_price
        if item.line_type == "labor":
            total_labor += total_price
        elif item.line_type == "parts":
            total_parts += total_price

        db.add(
            EstimateLineItem(
                estimate_id=estimate.id,
                line_type=item.line_type,
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                total_price=total_price,
                labor_hours=item.labor_hours,
                sort_order=item.sort_order or idx,
            )
        )

    estimate.total_labor = total_labor
    estimate.total_parts = total_parts
    estimate.total_amount = total_labor + total_parts
    estimate.status = EstimateStatus.EDITED
    if body.ai_rationale:
        estimate.ai_rationale = body.ai_rationale

    ro = db.get(RepairOrder, estimate.repair_order_id)
    if ro:
        ro.status = RepairOrderStatus.PENDING_ADVISOR_REVIEW

    edited_payload = json.dumps(
        [li.model_dump() for li in body.line_items], default=str
    )
    db.add(
        AdvisorReview(
            estimate_id=estimate.id,
            reviewer_id=body.reviewer_id,
            action=AdvisorReviewAction.EDITED,
            notes=body.notes,
            edited_payload=edited_payload,
        )
    )

    log_event(
        db,
        event_type="estimate_edited",
        actor_type="advisor",
        actor_id=str(body.reviewer_id) if body.reviewer_id else None,
        repair_order_id=estimate.repair_order_id,
        estimate_id=estimate.id,
        payload_before=before,
        payload_after=EstimateRead.model_validate(estimate).model_dump(),
    )
    db.commit()
    db.refresh(estimate)
    return EstimateRead.model_validate(estimate)
