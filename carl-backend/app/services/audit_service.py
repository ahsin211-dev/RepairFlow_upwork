import json
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def _serialize(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, default=str)


def log_event(
    db: Session,
    *,
    event_type: str,
    actor_type: str,
    actor_id: Optional[str] = None,
    repair_order_id: Optional[int] = None,
    estimate_id: Optional[int] = None,
    payload_before: Any = None,
    payload_after: Any = None,
) -> AuditLog:
    entry = AuditLog(
        repair_order_id=repair_order_id,
        estimate_id=estimate_id,
        actor_type=actor_type,
        actor_id=actor_id,
        event_type=event_type,
        payload_before=_serialize(payload_before),
        payload_after=_serialize(payload_after),
    )
    db.add(entry)
    db.flush()
    return entry
