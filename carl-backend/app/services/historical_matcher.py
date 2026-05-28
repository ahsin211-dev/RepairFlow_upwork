"""Search prior repair orders and canned jobs for estimate context."""

from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.repair_order import HistoricalJob, RepairOrder, TechnicianFinding


class HistoricalMatcher:
    def find_matches(self, db: Session, ro: RepairOrder, limit: int = 10) -> list[HistoricalJob]:
        keywords = self._extract_keywords(ro)
        if not keywords:
            return list(
                db.scalars(select(HistoricalJob).order_by(HistoricalJob.id.desc()).limit(limit)).all()
            )

        conditions = [
            HistoricalJob.description.ilike(f"%{word}%") for word in keywords[:8]
        ]
        query = (
            select(HistoricalJob)
            .where(or_(*conditions))
            .order_by(HistoricalJob.id.desc())
            .limit(limit)
        )
        matches = list(db.scalars(query).all())
        if matches:
            return matches
        return list(
            db.scalars(select(HistoricalJob).order_by(HistoricalJob.id.desc()).limit(limit)).all()
        )

    def _extract_keywords(self, ro: RepairOrder) -> list[str]:
        words: list[str] = []
        for finding in ro.technician_findings:
            for token in finding.content.lower().split():
                cleaned = "".join(c for c in token if c.isalnum())
                if len(cleaned) >= 4:
                    words.append(cleaned)
        if ro.vehicle and ro.vehicle.make:
            words.append(ro.vehicle.make.lower())
        return list(dict.fromkeys(words))

    def format_context(self, jobs: list[HistoricalJob]) -> str:
        if not jobs:
            return "No historical matches found."
        lines = []
        for job in jobs:
            lines.append(
                f"- [{job.canned_job_code or 'HIST'}] {job.description} "
                f"(labor {job.labor_hours}h, parts ${job.parts_cost})"
            )
        return "\n".join(lines)

    @staticmethod
    def seed_defaults(db: Session) -> None:
        """Insert sample canned jobs if table is empty."""
        existing = db.scalar(select(HistoricalJob).limit(1))
        if existing:
            return
        defaults = [
            HistoricalJob(
                canned_job_code="BRK-FRONT",
                description="Front brake pads and rotors replacement",
                category="brakes",
                labor_hours=Decimal("1.5"),
                parts_cost=Decimal("280.00"),
            ),
            HistoricalJob(
                canned_job_code="FLT-AIR",
                description="Engine air filter and cabin filter replacement",
                category="maintenance",
                labor_hours=Decimal("0.5"),
                parts_cost=Decimal("65.00"),
            ),
            HistoricalJob(
                canned_job_code="BAT-12V",
                description="12V battery test and replacement",
                category="electrical",
                labor_hours=Decimal("0.75"),
                parts_cost=Decimal("220.00"),
            ),
        ]
        db.add_all(defaults)
        db.commit()
