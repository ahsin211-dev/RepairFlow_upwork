"""Repair order ingestion from Shop-Ware payloads into PostgreSQL."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.repair_order import RepairOrder, TechnicianFinding, Vehicle
from app.models.repair_order import RepairOrderStatus
from app.services.audit_service import log_event
from app.services.shopware_client import ShopwareRepairOrderPayload


class ROIngestionService:
    def ingest(self, db: Session, payload: ShopwareRepairOrderPayload) -> RepairOrder:
        existing = db.scalar(
            select(RepairOrder).where(RepairOrder.external_id == payload.external_id)
        )
        if existing:
            ro = self._update_order(db, existing, payload)
            event = "repair_order_updated"
        else:
            ro = self._create_order(db, payload)
            event = "repair_order_ingested"

        log_event(
            db,
            repair_order_id=ro.id,
            event_type=event,
            actor="system",
            payload={"external_id": payload.external_id, "status": payload.status},
        )
        db.commit()
        db.refresh(ro)
        return ro

    def sync_batch(
        self, db: Session, payloads: list[ShopwareRepairOrderPayload]
    ) -> list[RepairOrder]:
        results: list[RepairOrder] = []
        for payload in payloads:
            ro = self.ingest(db, payload)
            results.append(ro)
        return results

    def get_by_id(self, db: Session, ro_id: int) -> RepairOrder | None:
        return db.scalar(
            select(RepairOrder)
            .where(RepairOrder.id == ro_id)
            .options(
                selectinload(RepairOrder.vehicle),
                selectinload(RepairOrder.technician_findings),
            )
        )

    def list_orders(self, db: Session, skip: int = 0, limit: int = 50) -> tuple[list[RepairOrder], int]:
        from sqlalchemy import func

        total = db.scalar(select(func.count()).select_from(RepairOrder)) or 0
        items = list(
            db.scalars(
                select(RepairOrder)
                .options(
                    selectinload(RepairOrder.vehicle),
                    selectinload(RepairOrder.technician_findings),
                )
                .order_by(RepairOrder.created_at.desc())
                .offset(skip)
                .limit(limit)
            ).all()
        )
        return items, int(total)

    def _create_order(self, db: Session, payload: ShopwareRepairOrderPayload) -> RepairOrder:
        ro = RepairOrder(
            external_id=payload.external_id,
            status=RepairOrderStatus.NEEDS_ESTIMATE.value,
            customer_name=payload.customer_name,
            customer_email=payload.customer_email,
            customer_phone=payload.customer_phone,
            shopware_status=payload.status,
        )
        db.add(ro)
        db.flush()
        self._upsert_vehicle(db, ro, payload)
        self._replace_findings(db, ro, payload)
        return ro

    def _update_order(
        self, db: Session, ro: RepairOrder, payload: ShopwareRepairOrderPayload
    ) -> RepairOrder:
        ro.customer_name = payload.customer_name
        ro.customer_email = payload.customer_email
        ro.customer_phone = payload.customer_phone
        ro.shopware_status = payload.status
        self._upsert_vehicle(db, ro, payload)
        self._replace_findings(db, ro, payload)
        return ro

    def _upsert_vehicle(
        self, db: Session, ro: RepairOrder, payload: ShopwareRepairOrderPayload
    ) -> None:
        vdata = payload.vehicle
        if not vdata:
            return
        if ro.vehicle:
            vehicle = ro.vehicle
        else:
            vehicle = Vehicle(repair_order_id=ro.id)
            db.add(vehicle)
        vehicle.vin = vdata.get("vin")
        vehicle.year = vdata.get("year")
        vehicle.make = vdata.get("make")
        vehicle.model = vdata.get("model")
        vehicle.mileage = vdata.get("mileage")

    def _replace_findings(
        self, db: Session, ro: RepairOrder, payload: ShopwareRepairOrderPayload
    ) -> None:
        for finding in list(ro.technician_findings):
            db.delete(finding)
        for note in payload.technician_notes:
            db.add(
                TechnicianFinding(
                    repair_order_id=ro.id,
                    note_type=note.get("note_type", "inspection"),
                    content=note.get("content", ""),
                )
            )
