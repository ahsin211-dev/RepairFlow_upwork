"""OpenAI-powered draft estimate generation."""

import json
from decimal import Decimal

from openai import OpenAI
from sqlalchemy.orm import Session, selectinload

from app.config import Settings
from app.models.estimate import DraftEstimate, EstimateLineItem, EstimateStatus
from app.models.repair_order import RepairOrder, RepairOrderStatus
from app.services.audit_service import log_event
from app.services.confidence_engine import ConfidenceEngine
from app.services.gmail_router import GmailRouter
from app.services.historical_matcher import HistoricalMatcher


class EstimateGenerator:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._matcher = HistoricalMatcher()
        self._confidence = ConfidenceEngine(settings)
        self._gmail = GmailRouter(settings)

    def generate(self, db: Session, ro_id: int) -> tuple[DraftEstimate, int]:
        ro = db.get(
            RepairOrder,
            ro_id,
            options=[
                selectinload(RepairOrder.vehicle),
                selectinload(RepairOrder.technician_findings),
            ],
        )
        if not ro:
            raise ValueError(f"Repair order {ro_id} not found")

        self._matcher.seed_defaults(db)
        historical = self._matcher.find_matches(db, ro)
        context = self._matcher.format_context(historical)

        line_items_data, raw_output = self._call_openai(ro, context)
        raw_with_meta = raw_output
        try:
            parsed_meta = json.loads(raw_output)
            parsed_meta["historical_matches"] = len(historical)
            raw_with_meta = json.dumps(parsed_meta)
        except json.JSONDecodeError:
            raw_with_meta = json.dumps(
                {"raw": raw_output, "historical_matches": len(historical)}
            )
        estimate = DraftEstimate(
            repair_order_id=ro.id,
            status=EstimateStatus.DRAFT.value,
            ai_raw_output=raw_with_meta,
        )
        db.add(estimate)
        db.flush()

        labor_total = Decimal("0")
        parts_total = Decimal("0")
        for item in line_items_data:
            labor_hours = Decimal(str(item.get("labor_hours", 0)))
            labor_rate = Decimal(str(item.get("labor_rate", 125)))
            parts_cost = Decimal(str(item.get("parts_cost", 0)))
            line_labor = labor_hours * labor_rate
            line_total = line_labor + parts_cost
            labor_total += line_labor
            parts_total += parts_cost
            db.add(
                EstimateLineItem(
                    estimate_id=estimate.id,
                    description=item["description"],
                    labor_hours=labor_hours,
                    labor_rate=labor_rate,
                    parts_cost=parts_cost,
                    line_total=line_total,
                )
            )

        estimate.total_labor = labor_total
        estimate.total_parts = parts_total
        estimate.total_amount = labor_total + parts_total

        score, reason, status = self._confidence.evaluate(
            estimate=estimate,
            historical_match_count=len(historical),
            line_item_count=len(line_items_data),
        )
        estimate.confidence_score = score
        estimate.escalation_reason = reason
        estimate.status = status.value

        ro.status = (
            RepairOrderStatus.PENDING_REVIEW.value
            if status in (EstimateStatus.ESCALATED, EstimateStatus.PENDING_REVIEW)
            else RepairOrderStatus.ESTIMATE_DRAFT.value
        )

        log_event(
            db,
            repair_order_id=ro.id,
            estimate_id=estimate.id,
            event_type="estimate_generated",
            actor="ai",
            payload={
                "confidence_score": str(score),
                "escalation_reason": reason,
                "status": status.value,
                "historical_matches": len(historical),
                "line_item_count": len(line_items_data),
            },
        )

        self._gmail.route_for_review(db, ro, estimate)

        db.commit()
        db.refresh(estimate)
        return estimate, len(historical)

    def _call_openai(self, ro: RepairOrder, historical_context: str) -> tuple[list[dict], str]:
        findings = "\n".join(f"- {f.content}" for f in ro.technician_findings)
        vehicle = ro.vehicle
        vehicle_desc = (
            f"{vehicle.year} {vehicle.make} {vehicle.model} ({vehicle.mileage} mi)"
            if vehicle
            else "Unknown vehicle"
        )

        prompt = f"""You are an automotive service advisor assistant. Create a draft repair estimate.

Vehicle: {vehicle_desc}
Customer: {ro.customer_name or 'Unknown'}

Technician findings:
{findings or 'None'}

Historical / canned job reference:
{historical_context}

Return JSON only with this shape:
{{
  "line_items": [
    {{
      "description": "string",
      "labor_hours": 0.0,
      "labor_rate": 125.0,
      "parts_cost": 0.0
    }}
  ]
}}
"""

        api_key = (self._settings.openai_api_key or "").strip()
        if not api_key or api_key.startswith("your-"):
            mock = self._mock_line_items(ro)
            return mock, json.dumps({"line_items": mock, "source": "mock"})

        client = OpenAI(api_key=self._settings.openai_api_key)
        response = client.chat.completions.create(
            model=self._settings.openai_model,
            messages=[
                {
                    "role": "system",
                    "content": "You output valid JSON only for automotive repair estimates.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )
        raw = response.choices[0].message.content or "{}"
        parsed = json.loads(raw)
        return parsed.get("line_items", []), raw

    def _mock_line_items(self, ro: RepairOrder) -> list[dict]:
        text = " ".join(f.content.lower() for f in ro.technician_findings)
        items: list[dict] = []
        if "brake" in text or "rotor" in text:
            items.append(
                {
                    "description": "Front brake pads and rotors",
                    "labor_hours": 1.5,
                    "labor_rate": 125,
                    "parts_cost": 280,
                }
            )
        if "filter" in text:
            items.append(
                {
                    "description": "Engine and cabin air filters",
                    "labor_hours": 0.5,
                    "labor_rate": 125,
                    "parts_cost": 65,
                }
            )
        if "battery" in text:
            items.append(
                {
                    "description": "12V battery replacement",
                    "labor_hours": 0.75,
                    "labor_rate": 125,
                    "parts_cost": 220,
                }
            )
        if not items:
            items.append(
                {
                    "description": "Diagnostic and recommended repairs (review required)",
                    "labor_hours": 1.0,
                    "labor_rate": 125,
                    "parts_cost": 0,
                }
            )
        return items
