import logging

from fastapi import FastAPI

from app.api import audit_logs, estimates, health, repair_orders
from app.config import get_settings

settings = get_settings()
logging.basicConfig(level=settings.log_level)

app = FastAPI(
    title="CARL v1",
    description="AI-assisted automotive repair estimate workflow backend",
    version="1.0.0",
)

app.include_router(health.router)
app.include_router(repair_orders.router)
app.include_router(estimates.router)
app.include_router(audit_logs.router)


@app.get("/")
def root() -> dict:
    return {"service": "carl-backend", "docs": "/docs"}
