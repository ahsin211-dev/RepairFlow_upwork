from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class VehicleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vin: Optional[str] = None
    year: Optional[int] = None
    make: Optional[str] = None
    model: Optional[str] = None
    mileage: Optional[int] = None
    license_plate: Optional[str] = None


class TechnicianFindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: Optional[str] = None
    description: str
    severity: Optional[str] = None
    created_at: datetime


class RepairOrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: str
    shopware_status: str
    status: str
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    customer_phone: Optional[str] = None
    advisor_notes: Optional[str] = None
    inspection_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    vehicle: Optional[VehicleRead] = None
    technician_findings: list[TechnicianFindingRead] = []


class RepairOrderListResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total": 2,
                "items": [
                    {
                        "id": 1,
                        "external_id": "SW-RO-1001",
                        "shopware_status": "Needs Estimate",
                        "status": "needs_estimate",
                        "customer_name": "Jane Smith",
                        "technician_findings": [],
                    }
                ],
            }
        }
    )

    items: list[RepairOrderRead]
    total: int


class RepairOrderSyncResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"synced_count": 2, "repair_order_ids": [1, 2]}
        }
    )

    synced_count: int
    repair_order_ids: list[int]
