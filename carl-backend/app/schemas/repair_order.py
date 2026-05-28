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
    items: list[RepairOrderRead]
    total: int


class RepairOrderSyncResponse(BaseModel):
    synced_count: int
    repair_order_ids: list[int]
