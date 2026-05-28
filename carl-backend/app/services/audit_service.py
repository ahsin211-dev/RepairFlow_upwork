from typing import Any

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def log_event(
    db: Session,
    *,
    repair_order_id: int,
    event_type: str,
    actor: str = "system",
    estimate_id: int | None = None,
    payload: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        repair_order_id=repair_order_id,
        estimate_id=estimate_id,
        event_type=event_type,
        actor=actor,
        payload=payload,
    )
    db.add(entry)
    db.flush()
    return entry
