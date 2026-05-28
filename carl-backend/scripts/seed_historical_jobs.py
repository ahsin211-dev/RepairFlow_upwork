"""Seed canned / historical jobs for local development."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models.repair_order import HistoricalJob

SAMPLE_JOBS = [
    {
        "vehicle_make": "Honda",
        "vehicle_model": "Accord",
        "vehicle_year": 2019,
        "job_code": "BRK-FRT-PAD",
        "description": "Front brake pad replacement",
        "labor_hours": 1.5,
        "parts_cost": 89.99,
        "labor_cost": 180.0,
        "is_canned_job": True,
    },
    {
        "vehicle_make": "Tesla",
        "vehicle_model": "Model S",
        "vehicle_year": 2017,
        "job_code": "HVAC-REFILL",
        "description": "AC refrigerant recharge and leak test",
        "labor_hours": 2.0,
        "parts_cost": 45.0,
        "labor_cost": 240.0,
        "is_canned_job": True,
    },
]


def main() -> None:
    db = SessionLocal()
    try:
        existing = db.scalar(select(func.count()).select_from(HistoricalJob)) or 0
        if existing:
            print(f"Skipping seed; {existing} historical job(s) already exist.")
            return
        for job in SAMPLE_JOBS:
            db.add(HistoricalJob(**job))
        db.commit()
        print(f"Seeded {len(SAMPLE_JOBS)} historical jobs.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
