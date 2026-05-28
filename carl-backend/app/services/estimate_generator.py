"""OpenAI-powered draft estimate generation."""

import json
from typing import Any

from openai import OpenAI
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.estimate import DraftEstimate, EstimateLineItem, EstimateStatus
from app.models.repair_order import RepairOrder, RepairOrderStatus
from app.services.audit_service import log_event
from app.services.confidence_engine import score_estimate
from app.services.historical_matcher import find_similar_jobs, format_historical_context


def _build_prompt(repair_order: RepairOrder, historical_context: str) -> str:
    vehicle = repair_order.vehicle
    vehicle_str = "Unknown vehicle"
    if vehicle:
        vehicle_str = f"{vehicle.year or ''} {vehicle.make or ''} {vehicle.model or ''}".strip()

    findings = "\n".join(
        f"- [{f.category}] {f.description} (severity: {f.severity})"
        for f in repair_order.technician_findings
    )
    return f"""You are an automotive repair estimator. Generate a draft repair estimate as JSON.

Vehicle: {vehicle_str}
VIN: {getattr(vehicle, 'vin', 'N/A')}
Mileage: {getattr(vehicle, 'mileage', 'N/A')}
Inspection notes: {repair_order.inspection_notes or 'None'}

Technician findings:
{findings or 'None'}

Historical / canned job reference:
{historical_context}

Respond with ONLY valid JSON in this shape:
{{
  "rationale": "brief explanation",
  "line_items": [
    {{
      "line_type": "labor|parts|fee",
      "description": "string",
      "quantity": 1.0,
      "unit_price": 0.0,
      "total_price": 0.0,
      "labor_hours": null
    }}
  ]
}}
"""


def _parse_ai_response(content: str) -> dict[str, Any]:
    text = content.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    return json.loads(text)


def _mock_ai_response(repair_order: RepairOrder) -> dict[str, Any]:
    return {
        "rationale": "Mock estimate based on technician findings (no OpenAI key configured).",
        "line_items": [
            {
                "line_type": "labor",
                "description": "Brake pad replacement - front axle",
                "quantity": 1.0,
                "unit_price": 180.0,
                "total_price": 180.0,
                "labor_hours": 1.5,
            },
            {
                "line_type": "parts",
                "description": "Front brake pad set",
                "quantity": 1.0,
                "unit_price": 89.99,
                "total_price": 89.99,
                "labor_hours": None,
            },
        ],
    }


async def generate_draft_estimate(db: Session, repair_order: RepairOrder) -> DraftEstimate:
    settings = get_settings()
    similar_jobs = find_similar_jobs(db, repair_order)
    historical_context = format_historical_context(similar_jobs)
    prompt = _build_prompt(repair_order, historical_context)

    if settings.openai_api_key:
        client = OpenAI(api_key=settings.openai_api_key)
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {
                    "role": "system",
                    "content": "You output only valid JSON for automotive repair estimates.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        raw = response.choices[0].message.content or "{}"
        parsed = _parse_ai_response(raw)
    else:
        raw = json.dumps(_mock_ai_response(repair_order))
        parsed = _mock_ai_response(repair_order)

    line_items_data = parsed.get("line_items", [])
    total_labor = 0.0
    total_parts = 0.0

    estimate = DraftEstimate(
        repair_order_id=repair_order.id,
        status=EstimateStatus.PENDING_REVIEW,
        ai_rationale=parsed.get("rationale"),
        raw_ai_response=raw,
    )
    db.add(estimate)
    db.flush()

    for idx, item in enumerate(line_items_data):
        total_price = item.get("total_price")
        if total_price is None:
            total_price = item.get("quantity", 1) * item.get("unit_price", 0)
        line_type = item.get("line_type", "labor")
        if line_type == "labor":
            total_labor += float(total_price)
        elif line_type == "parts":
            total_parts += float(total_price)

        db.add(
            EstimateLineItem(
                estimate_id=estimate.id,
                line_type=line_type,
                description=item.get("description", ""),
                quantity=float(item.get("quantity", 1)),
                unit_price=float(item.get("unit_price", 0)),
                total_price=float(total_price),
                labor_hours=item.get("labor_hours"),
                sort_order=idx,
            )
        )

    estimate.total_labor = total_labor
    estimate.total_parts = total_parts
    estimate.total_amount = total_labor + total_parts

    confidence = score_estimate(repair_order, estimate, similar_jobs)
    estimate.confidence_score = confidence.score
    estimate.approve_ready = confidence.approve_ready
    estimate.escalation_reason = confidence.escalation_reason

    repair_order.status = RepairOrderStatus.PENDING_ADVISOR_REVIEW

    log_event(
        db,
        event_type="estimate_generated",
        actor_type="ai",
        repair_order_id=repair_order.id,
        estimate_id=estimate.id,
        payload_after={
            "confidence_score": confidence.score,
            "approve_ready": confidence.approve_ready,
            "line_item_count": len(line_items_data),
        },
    )

    db.commit()
    db.refresh(estimate)
    return estimate
