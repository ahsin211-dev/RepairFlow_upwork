from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class EstimateLineItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    description: str
    labor_hours: Decimal
    labor_rate: Decimal
    parts_cost: Decimal
    line_total: Decimal


class EstimateLineItemInput(BaseModel):
    description: str
    labor_hours: Decimal = Field(default=Decimal("0"))
    labor_rate: Decimal = Field(default=Decimal("125"))
    parts_cost: Decimal = Field(default=Decimal("0"))


class EstimateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repair_order_id: int
    status: str
    confidence_score: Decimal | None
    escalation_reason: str | None
    total_labor: Decimal
    total_parts: Decimal
    total_amount: Decimal
    created_at: datetime
    updated_at: datetime
    line_items: list[EstimateLineItemRead] = []


class EstimateGenerateResponse(BaseModel):
    estimate: EstimateRead
    confidence_score: Decimal
    escalation_reason: str | None
    historical_matches: int


class EstimateEditRequest(BaseModel):
    advisor_email: str | None = None
    notes: str | None = None
    line_items: list[EstimateLineItemInput]


class EstimateRejectRequest(BaseModel):
    advisor_email: str | None = None
    notes: str | None = None


class EstimateApproveRequest(BaseModel):
    advisor_email: str | None = None
    notes: str | None = None
