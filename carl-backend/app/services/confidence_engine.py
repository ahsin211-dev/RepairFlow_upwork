"""Confidence scoring and advisor escalation decisions."""

from dataclasses import dataclass
from typing import Optional

from app.models.estimate import DraftEstimate
from app.models.repair_order import HistoricalJob, RepairOrder


@dataclass
class ConfidenceResult:
    score: float
    approve_ready: bool
    escalation_reason: Optional[str] = None


def score_estimate(
    repair_order: RepairOrder,
    estimate: DraftEstimate,
    similar_jobs: list[HistoricalJob],
) -> ConfidenceResult:
    score = 0.5
    reasons: list[str] = []

    if similar_jobs:
        score += 0.15
    else:
        reasons.append("No matching historical or canned jobs")

    findings_count = len(repair_order.technician_findings)
    if findings_count == 0:
        score -= 0.2
        reasons.append("No technician findings on RO")
    elif findings_count <= 3:
        score += 0.1

    high_severity = any(
        (f.severity or "").lower() == "high"
        for f in repair_order.technician_findings
    )
    if high_severity:
        score -= 0.1
        reasons.append("High-severity finding requires advisor review")

    if not repair_order.inspection_notes:
        score -= 0.05
        reasons.append("Missing inspection notes")

    total = estimate.total_amount or 0
    if total > 2000:
        score -= 0.15
        reasons.append(f"Estimate total ${total:.2f} exceeds auto-approve threshold")
    elif total > 0:
        score += 0.05

    if estimate.total_labor and estimate.total_parts:
        score += 0.05

    score = max(0.0, min(1.0, round(score, 2)))
    approve_ready = score >= 0.85 and not reasons

    escalation_reason = None
    if not approve_ready:
        escalation_reason = "; ".join(reasons) if reasons else "Confidence below threshold"

    return ConfidenceResult(
        score=score,
        approve_ready=approve_ready,
        escalation_reason=escalation_reason,
    )
