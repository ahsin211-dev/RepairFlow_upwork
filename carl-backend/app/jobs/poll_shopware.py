"""Background job: poll Shop-Ware for repair orders needing estimates."""

import asyncio
import logging

from app.database import SessionLocal
from app.services.ro_ingestion import sync_repair_orders
from app.services.shopware_client import ShopwareClient

logger = logging.getLogger(__name__)


async def poll_once() -> int:
    client = ShopwareClient()
    payloads = await client.fetch_repair_orders_needing_estimate()
    if not payloads:
        return 0

    db = SessionLocal()
    try:
        orders = sync_repair_orders(db, payloads)
        logger.info("Polled %d repair order(s) from Shop-Ware", len(orders))
        return len(orders)
    finally:
        db.close()


async def run_poll_loop(interval_seconds: int) -> None:
    while True:
        try:
            await poll_once()
        except Exception:
            logger.exception("Shop-Ware poll failed")
        await asyncio.sleep(interval_seconds)
