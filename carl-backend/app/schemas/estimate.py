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
    line_type: str = Field("labor", examples=["labor", "parts", "fee"])
    description: str = Field(..., examples=["Front brake pad replacement"])
    quantity: float = Field(1.0, examples=[1.0])
    unit_price: float = Field(0.0, examples=[180.0])
    total_price: Optional[float] = Field(None, examples=[180.0])
    labor_hours: Optional[float] = Field(None, examples=[1.5])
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
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "estimate_id": 1,
                "repair_order_id": 1,
                "confidence_score": 0.72,
                "approve_ready": False,
                "escalation_reason": "High-severity finding requires advisor review",
            }
        }
    )

    estimate_id: int
    repair_order_id: int
    confidence_score: float
    approve_ready: bool
    escalation_reason: Optional[str] = None


class EstimateRejectRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "notes": "Labor hours too low for this vehicle",
                "reviewer_id": 1,
            }
        }
    )

    notes: Optional[str] = None
    reviewer_id: Optional[int] = None


class EstimateEditRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "reviewer_id": 1,
                "notes": "Adjusted labor per shop standard",
                "line_items": [
                    {
                        "line_type": "labor",
                        "description": "Front brake pad replacement",
                        "quantity": 1,
                        "unit_price": 195.0,
                        "total_price": 195.0,
                        "labor_hours": 1.75,
                    }
                ],
            }
        }
    )

    reviewer_id: Optional[int] = None
    notes: Optional[str] = None
    line_items: list[EstimateLineItemInput] = Field(default_factory=list)
    ai_rationale: Optional[str] = None
