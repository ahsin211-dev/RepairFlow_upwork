from datetime import datetime

from pydantic import BaseModel, ConfigDict


class VehicleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vin: str | None
    year: int | None
    make: str | None
    model: str | None
    mileage: int | None


class TechnicianFindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    note_type: str
    content: str
    created_at: datetime


class RepairOrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: str
    status: str
    customer_name: str | None
    customer_email: str | None
    customer_phone: str | None
    shopware_status: str | None
    created_at: datetime
    updated_at: datetime
    vehicle: VehicleRead | None = None
    technician_findings: list[TechnicianFindingRead] = []


class RepairOrderListResponse(BaseModel):
    items: list[RepairOrderRead]
    total: int


class RepairOrderSyncResponse(BaseModel):
    synced_count: int
    repair_order_ids: list[int]
