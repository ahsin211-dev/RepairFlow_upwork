"""Confidence scoring and advisor escalation decisions."""

from decimal import Decimal

from app.config import Settings
from app.models.estimate import DraftEstimate, EstimateStatus


class ConfidenceEngine:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def evaluate(
        self,
        *,
        estimate: DraftEstimate,
        historical_match_count: int,
        line_item_count: int,
    ) -> tuple[Decimal, str | None, EstimateStatus]:
        score = Decimal("0.50")
        reasons: list[str] = []

        if historical_match_count >= 2:
            score += Decimal("0.20")
        elif historical_match_count == 1:
            score += Decimal("0.10")
        else:
            reasons.append("No strong historical job matches")

        if line_item_count == 0:
            score -= Decimal("0.30")
            reasons.append("Estimate has no line items")
        elif line_item_count <= 4:
            score += Decimal("0.10")
        else:
            score -= Decimal("0.05")
            reasons.append("Complex estimate with many line items")

        if estimate.total_amount > Decimal("1500"):
            score -= Decimal("0.15")
            reasons.append("High dollar total requires advisor review")
        elif estimate.total_amount < Decimal("50"):
            score -= Decimal("0.10")
            reasons.append("Unusually low estimate total")

        score = max(Decimal("0"), min(Decimal("1"), score))
        escalation_reason = "; ".join(reasons) if reasons else None

        if score >= Decimal(str(self._settings.confidence_auto_approve_threshold)):
            status = EstimateStatus.APPROVE_READY
        elif score < Decimal(str(self._settings.confidence_escalation_threshold)):
            status = EstimateStatus.ESCALATED
            if not escalation_reason:
                escalation_reason = "Confidence below escalation threshold"
        else:
            status = EstimateStatus.PENDING_REVIEW

        return score, escalation_reason, status
