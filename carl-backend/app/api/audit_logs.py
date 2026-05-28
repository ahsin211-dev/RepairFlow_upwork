from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit_log import AuditLog

router = APIRouter(prefix="/audit-logs", tags=["audit-logs"])


@router.get("/{ro_id}")
def list_audit_logs(ro_id: int, db: Session = Depends(get_db)) -> list[dict]:
    logs = list(
        db.scalars(
            select(AuditLog)
            .where(AuditLog.repair_order_id == ro_id)
            .order_by(AuditLog.created_at.desc())
        ).all()
    )
    return [
        {
            "id": log.id,
            "repair_order_id": log.repair_order_id,
            "estimate_id": log.estimate_id,
            "event_type": log.event_type,
            "actor": log.actor,
            "payload": log.payload,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]
