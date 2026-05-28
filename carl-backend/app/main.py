import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.api import audit_logs, estimates, health, repair_orders
from app.config import get_settings
from app.jobs.poll_shopware import run_poll_loop
from app.openapi import (
    OPENAPI_DESCRIPTION,
    OPENAPI_TAGS,
    OPENAPI_TITLE,
    OPENAPI_VERSION,
    OPENAPI_SERVERS,
    SWAGGER_UI_PARAMETERS,
)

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
    title=OPENAPI_TITLE,
    description=OPENAPI_DESCRIPTION,
    version=OPENAPI_VERSION,
    lifespan=lifespan,
    openapi_tags=OPENAPI_TAGS,
    servers=OPENAPI_SERVERS,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    swagger_ui_parameters=SWAGGER_UI_PARAMETERS,
    contact={
        "name": "CARL / RepairFlow",
    },
    license_info={
        "name": "Proprietary",
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(repair_orders.router)
app.include_router(estimates.router)
app.include_router(audit_logs.router)


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    """Redirect browser root to Swagger UI."""
    return RedirectResponse(url="/docs")
