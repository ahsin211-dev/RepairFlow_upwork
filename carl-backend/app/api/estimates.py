from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import Settings, get_settings
from app.database import get_db
from app.models.estimate import DraftEstimate
from app.schemas.estimate import (
    EstimateApproveRequest,
    EstimateEditRequest,
    EstimateGenerateResponse,
    EstimateRead,
    EstimateRejectRequest,
)
from app.services.advisor_review import AdvisorReviewService
from app.services.estimate_generator import EstimateGenerator
from app.services.ro_ingestion import ROIngestionService

router = APIRouter(prefix="/estimates", tags=["estimates"])


@router.post("/generate/{ro_id}", response_model=EstimateGenerateResponse)
def generate_estimate(
    ro_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> EstimateGenerateResponse:
    if not ROIngestionService().get_by_id(db, ro_id):
        raise HTTPException(status_code=404, detail="Repair order not found")

    generator = EstimateGenerator(settings)
    try:
        estimate, historical_matches = generator.generate(db, ro_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    estimate = db.scalar(
        select(DraftEstimate)
        .where(DraftEstimate.id == estimate.id)
        .options(selectinload(DraftEstimate.line_items))
    )

    return EstimateGenerateResponse(
        estimate=EstimateRead.model_validate(estimate),
        confidence_score=estimate.confidence_score or 0,
        escalation_reason=estimate.escalation_reason,
        historical_matches=historical_matches,
    )


@router.get("/{estimate_id}", response_model=EstimateRead)
def get_estimate(estimate_id: int, db: Session = Depends(get_db)) -> EstimateRead:
    estimate = AdvisorReviewService().get_estimate(db, estimate_id)
    if not estimate:
        raise HTTPException(status_code=404, detail="Estimate not found")
    return EstimateRead.model_validate(estimate)


@router.post("/{estimate_id}/approve", response_model=EstimateRead)
def approve_estimate(
    estimate_id: int,
    body: EstimateApproveRequest | None = None,
    db: Session = Depends(get_db),
) -> EstimateRead:
    service = AdvisorReviewService()
    try:
        estimate = service.approve(
            db,
            estimate_id,
            advisor_email=body.advisor_email if body else None,
            notes=body.notes if body else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    estimate = service.get_estimate(db, estimate_id)
    return EstimateRead.model_validate(estimate)


@router.post("/{estimate_id}/reject", response_model=EstimateRead)
def reject_estimate(
    estimate_id: int,
    body: EstimateRejectRequest,
    db: Session = Depends(get_db),
) -> EstimateRead:
    service = AdvisorReviewService()
    try:
        service.reject(db, estimate_id, body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    estimate = service.get_estimate(db, estimate_id)
    return EstimateRead.model_validate(estimate)


@router.post("/{estimate_id}/edit", response_model=EstimateRead)
def edit_estimate(
    estimate_id: int,
    body: EstimateEditRequest,
    db: Session = Depends(get_db),
) -> EstimateRead:
    service = AdvisorReviewService()
    try:
        service.edit(db, estimate_id, body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    estimate = service.get_estimate(db, estimate_id)
    return EstimateRead.model_validate(estimate)

