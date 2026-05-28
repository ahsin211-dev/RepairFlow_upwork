"""Gmail / Google Workspace routing placeholder for advisor notifications."""

import logging

from sqlalchemy.orm import Session

from app.config import Settings
from app.models.estimate import DraftEstimate, EstimateStatus
from app.models.repair_order import RepairOrder
from app.services.audit_service import log_event

logger = logging.getLogger(__name__)


class GmailRouter:
    """
    MVP placeholder: logs routing intent and audit events.
    Wire to Gmail API / Workspace in a future iteration.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def route_for_review(
        self,
        db: Session,
        ro: RepairOrder,
        estimate: DraftEstimate,
    ) -> None:
        if not self._settings.gmail_routing_enabled:
            return

        if estimate.status not in (
            EstimateStatus.ESCALATED.value,
            EstimateStatus.PENDING_REVIEW.value,
        ):
            return

        subject = f"[CARL] Estimate review RO {ro.external_id}"
        body = (
            f"Repair order {ro.external_id} needs advisor review.\n"
            f"Estimate #{estimate.id} — confidence {estimate.confidence_score}\n"
            f"Reason: {estimate.escalation_reason or 'N/A'}\n"
        )
        logger.info(
            "Gmail route → %s | %s",
            self._settings.gmail_advisor_email,
            subject,
        )
        log_event(
            db,
            repair_order_id=ro.id,
            estimate_id=estimate.id,
            event_type="gmail_routed",
            actor="system",
            payload={
                "to": self._settings.gmail_advisor_email,
                "subject": subject,
                "body_preview": body[:500],
            },
        )
