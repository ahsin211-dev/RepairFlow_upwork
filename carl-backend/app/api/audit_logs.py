from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit_log import AuditLog

router = APIRouter(prefix="/audit-logs", tags=["audit-logs"])


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repair_order_id: int | None
    estimate_id: int | None
    actor_type: str = Field(description="e.g. system, ai, advisor")
    actor_id: str | None
    event_type: str = Field(description="e.g. estimate_generated, estimate_approved")
    payload_before: str | None
    payload_after: str | None
    created_at: str


@router.get(
    "/{ro_id}",
    response_model=list[AuditLogRead],
    summary="List audit logs for repair order",
    description=(
        "Returns chronological audit events for a repair order: ingestion, "
        "AI generation, and advisor approve/reject/edit actions."
    ),
)
def list_audit_logs_for_ro(ro_id: int, db: Session = Depends(get_db)) -> list[AuditLogRead]:
    stmt = (
        select(AuditLog)
        .where(AuditLog.repair_order_id == ro_id)
        .order_by(AuditLog.created_at.desc())
    )
    logs = list(db.scalars(stmt).all())
    return [
        AuditLogRead(
            id=log.id,
            repair_order_id=log.repair_order_id,
            estimate_id=log.estimate_id,
            actor_type=log.actor_type,
            actor_id=log.actor_id,
            event_type=log.event_type,
            payload_before=log.payload_before,
            payload_after=log.payload_after,
            created_at=log.created_at.isoformat(),
        )
        for log in logs
    ]
