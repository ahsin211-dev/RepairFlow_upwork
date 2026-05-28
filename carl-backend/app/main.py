import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import audit_logs, estimates, health, repair_orders
from app.config import get_settings
from app.jobs.poll_shopware import run_poll_loop

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    poll_task = None
    if not settings.disable_poll_loop:
        poll_task = asyncio.create_task(
            run_poll_loop(settings.poll_interval_seconds)
        )
        logger.info(
            "Started Shop-Ware poll loop (interval=%ss)",
            settings.poll_interval_seconds,
        )
    yield
    if poll_task:
        poll_task.cancel()
        try:
            await poll_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="CARL Backend",
    description="AI-assisted automotive repair estimate workflow (v1 MVP)",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(repair_orders.router)
app.include_router(estimates.router)
app.include_router(audit_logs.router)
