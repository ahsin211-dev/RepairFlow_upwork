from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models.repair_order import RepairOrder
from app.schemas.repair_order import (
    RepairOrderListResponse,
    RepairOrderRead,
    RepairOrderSyncResponse,
)
from app.services.ro_ingestion import sync_repair_orders
from app.services.shopware_client import ShopwareClient

router = APIRouter(prefix="/repair-orders", tags=["repair-orders"])


def _load_options():
    return [
        selectinload(RepairOrder.vehicle),
        selectinload(RepairOrder.technician_findings),
    ]


@router.post(
    "/sync",
    response_model=RepairOrderSyncResponse,
    summary="Sync repair orders from Shop-Ware",
    description=(
        "Fetches repair orders with status **Needs Estimate** from the Shop-Ware API "
        "and upserts them into PostgreSQL (vehicle, customer, technician findings). "
        "Uses mock payloads when `SHOPWARE_API_KEY` is not set."
    ),
)
async def sync_from_shopware(db: Session = Depends(get_db)) -> RepairOrderSyncResponse:
    client = ShopwareClient()
    payloads = await client.fetch_repair_orders_needing_estimate()
    orders = sync_repair_orders(db, payloads)
    return RepairOrderSyncResponse(
        synced_count=len(orders),
        repair_order_ids=[ro.id for ro in orders],
    )


@router.get(
    "",
    response_model=RepairOrderListResponse,
    summary="List repair orders",
    description="Paginated list of ingested repair orders, newest first.",
)
def list_repair_orders(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
    db: Session = Depends(get_db),
) -> RepairOrderListResponse:
    total = db.scalar(select(func.count()).select_from(RepairOrder)) or 0
    stmt = (
        select(RepairOrder)
        .options(*_load_options())
        .order_by(RepairOrder.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    items = list(db.scalars(stmt).all())
    return RepairOrderListResponse(
        items=[RepairOrderRead.model_validate(ro) for ro in items],
        total=total,
    )


@router.get(
    "/{ro_id}",
    response_model=RepairOrderRead,
    summary="Get repair order by ID",
    description="Returns a single repair order with vehicle and technician findings.",
    responses={404: {"description": "Repair order not found"}},
)
def get_repair_order(ro_id: int, db: Session = Depends(get_db)) -> RepairOrderRead:
    ro = db.scalar(
        select(RepairOrder).where(RepairOrder.id == ro_id).options(*_load_options())
    )
    if not ro:
        raise HTTPException(status_code=404, detail="Repair order not found")
    return RepairOrderRead.model_validate(ro)
