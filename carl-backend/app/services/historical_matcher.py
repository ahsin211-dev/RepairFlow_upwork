"""Search prior repair orders and canned jobs for estimate context."""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.repair_order import HistoricalJob, RepairOrder


def find_similar_jobs(
    db: Session,
    repair_order: RepairOrder,
    *,
    limit: int = 10,
) -> list[HistoricalJob]:
    vehicle = repair_order.vehicle
    stmt = select(HistoricalJob)

    if vehicle and (vehicle.make or vehicle.model):
        conditions = []
        if vehicle.make:
            conditions.append(HistoricalJob.vehicle_make.ilike(vehicle.make))
        if vehicle.model:
            conditions.append(HistoricalJob.vehicle_model.ilike(vehicle.model))
        if conditions:
            stmt = stmt.where(or_(*conditions))

    stmt = stmt.order_by(HistoricalJob.is_canned_job.desc()).limit(limit)
    return list(db.scalars(stmt).all())


def format_historical_context(jobs: list[HistoricalJob]) -> str:
    if not jobs:
        return "No similar historical jobs found."
    lines = []
    for job in jobs:
        prefix = "[Canned]" if job.is_canned_job else "[Historical RO]"
        lines.append(
            f"{prefix} {job.description} | labor_hrs={job.labor_hours} "
            f"parts=${job.parts_cost} labor=${job.labor_cost}"
        )
    return "\n".join(lines)
