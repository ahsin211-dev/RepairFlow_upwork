from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.schemas.repair_order import (
    RepairOrderListResponse,
    RepairOrderRead,
    RepairOrderSyncResponse,
)
from app.services.ro_ingestion import ROIngestionService
from app.services.shopware_client import ShopwareClient

router = APIRouter(prefix="/repair-orders", tags=["repair-orders"])


@router.post("/sync", response_model=RepairOrderSyncResponse)
async def sync_repair_orders(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> RepairOrderSyncResponse:
    client = ShopwareClient(settings)
    payloads = await client.fetch_repair_orders_needing_estimate()
    ingestion = ROIngestionService()
    orders = ingestion.sync_batch(db, payloads)
    return RepairOrderSyncResponse(
        synced_count=len(orders),
        repair_order_ids=[o.id for o in orders],
    )


@router.get("", response_model=RepairOrderListResponse)
def list_repair_orders(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
) -> RepairOrderListResponse:
    ingestion = ROIngestionService()
    items, total = ingestion.list_orders(db, skip=skip, limit=limit)
    return RepairOrderListResponse(
        items=[RepairOrderRead.model_validate(i) for i in items],
        total=total,
    )


@router.get("/{ro_id}", response_model=RepairOrderRead)
def get_repair_order(ro_id: int, db: Session = Depends(get_db)) -> RepairOrderRead:
    ingestion = ROIngestionService()
    ro = ingestion.get_by_id(db, ro_id)
    if not ro:
        raise HTTPException(status_code=404, detail="Repair order not found")
    return RepairOrderRead.model_validate(ro)
