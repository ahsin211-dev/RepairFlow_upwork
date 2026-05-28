"""Gmail / Google Workspace routing for advisor notifications (placeholder)."""

import logging

from app.config import get_settings
from app.models.estimate import DraftEstimate
from app.models.repair_order import RepairOrder

logger = logging.getLogger(__name__)


class GmailRouter:
    """Routes estimates to advisors via email when enabled."""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def notify_advisor_for_review(
        self,
        repair_order: RepairOrder,
        estimate: DraftEstimate,
    ) -> bool:
        if not self.settings.gmail_enabled:
            logger.info(
                "Gmail routing disabled; skipping notification for estimate %s",
                estimate.id,
            )
            return False

        recipient = self.settings.advisor_notification_email
        if not recipient:
            logger.warning("Gmail enabled but ADVISOR_NOTIFICATION_EMAIL not set")
            return False

        subject = (
            f"[CARL] Estimate review needed - RO {repair_order.external_id}"
        )
        body = (
            f"Repair order {repair_order.external_id} has a draft estimate "
            f"(ID {estimate.id}) ready for review.\n"
            f"Confidence: {estimate.confidence_score}\n"
            f"Approve ready: {estimate.approve_ready}\n"
            f"Escalation: {estimate.escalation_reason or 'N/A'}\n"
        )

        # Placeholder: integrate Google Gmail API with service account JSON
        logger.info(
            "Would send email to %s | subject=%s | body_len=%d",
            recipient,
            subject,
            len(body),
        )
        return True
