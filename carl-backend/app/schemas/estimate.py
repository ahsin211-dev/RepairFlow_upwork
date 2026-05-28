from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class EstimateLineItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    line_type: str
    description: str
    quantity: float
    unit_price: float
    total_price: float
    labor_hours: Optional[float] = None
    sort_order: int


class EstimateLineItemInput(BaseModel):
    line_type: str = "labor"
    description: str
    quantity: float = 1.0
    unit_price: float = 0.0
    total_price: Optional[float] = None
    labor_hours: Optional[float] = None
    sort_order: int = 0


class EstimateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repair_order_id: int
    status: str
    confidence_score: Optional[float] = None
    escalation_reason: Optional[str] = None
    approve_ready: bool
    ai_rationale: Optional[str] = None
    total_labor: Optional[float] = None
    total_parts: Optional[float] = None
    total_amount: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    line_items: list[EstimateLineItemRead] = []


class EstimateGenerateResponse(BaseModel):
    estimate_id: int
    repair_order_id: int
    confidence_score: float
    approve_ready: bool
    escalation_reason: Optional[str] = None


class EstimateRejectRequest(BaseModel):
    notes: Optional[str] = None
    reviewer_id: Optional[int] = None


class EstimateEditRequest(BaseModel):
    reviewer_id: Optional[int] = None
    notes: Optional[str] = None
    line_items: list[EstimateLineItemInput] = Field(default_factory=list)
    ai_rationale: Optional[str] = None
