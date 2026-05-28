from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    summary="Health check",
    description="Verifies the API is running and can reach PostgreSQL.",
    responses={
        200: {
            "description": "Service healthy",
            "content": {
                "application/json": {
                    "example": {"status": "ok", "service": "carl-backend"}
                }
            },
        },
        503: {"description": "Database unreachable"},
    },
)
def health_check(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "service": "carl-backend"}
