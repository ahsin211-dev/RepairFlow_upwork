"""Repair order ingestion from Shop-Ware payloads into PostgreSQL."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.repair_order import (
    RepairOrder,
    RepairOrderStatus,
    TechnicianFinding,
    Vehicle,
)
from app.services.audit_service import log_event


def ingest_repair_order(db: Session, payload: dict[str, Any]) -> RepairOrder:
    external_id = str(payload.get("id", payload.get("external_id", "")))
    existing = db.scalar(
        select(RepairOrder).where(RepairOrder.external_id == external_id)
    )

    customer = payload.get("customer", {})
    vehicle_data = payload.get("vehicle", {})
    shopware_status = payload.get("status", "Needs Estimate")

    if existing:
        ro = existing
        ro.shopware_status = shopware_status
        ro.customer_name = customer.get("name", ro.customer_name)
        ro.customer_email = customer.get("email", ro.customer_email)
        ro.customer_phone = customer.get("phone", ro.customer_phone)
        ro.inspection_notes = payload.get("inspection_notes", ro.inspection_notes)
        event = "repair_order_updated"
    else:
        ro = RepairOrder(
            external_id=external_id,
            shopware_status=shopware_status,
            status=RepairOrderStatus.NEEDS_ESTIMATE,
            customer_name=customer.get("name"),
            customer_email=customer.get("email"),
            customer_phone=customer.get("phone"),
            inspection_notes=payload.get("inspection_notes"),
        )
        db.add(ro)
        db.flush()
        event = "repair_order_created"

    if ro.vehicle:
        vehicle = ro.vehicle
    else:
        vehicle = Vehicle(repair_order_id=ro.id)
        db.add(vehicle)

    vehicle.vin = vehicle_data.get("vin")
    vehicle.year = vehicle_data.get("year")
    vehicle.make = vehicle_data.get("make")
    vehicle.model = vehicle_data.get("model")
    vehicle.mileage = vehicle_data.get("mileage")
    vehicle.license_plate = vehicle_data.get("license_plate")

    if not existing:
        for finding in payload.get("technician_findings", []):
            db.add(
                TechnicianFinding(
                    repair_order_id=ro.id,
                    category=finding.get("category"),
                    description=finding.get("description", ""),
                    severity=finding.get("severity"),
                )
            )

    log_event(
        db,
        event_type=event,
        actor_type="system",
        repair_order_id=ro.id,
        payload_after={"external_id": external_id, "status": shopware_status},
    )
    db.flush()
    return ro


def sync_repair_orders(db: Session, payloads: list[dict[str, Any]]) -> list[RepairOrder]:
    results: list[RepairOrder] = []
    for payload in payloads:
        results.append(ingest_repair_order(db, payload))
    db.commit()
    for ro in results:
        db.refresh(ro)
    return results
