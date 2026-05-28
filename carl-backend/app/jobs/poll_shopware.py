"""
Shop-Ware polling job.

Run once:
  python -m app.jobs.poll_shopware

Loop (background poller):
  python -m app.jobs.poll_shopware --loop
"""

import argparse
import asyncio
import logging
import time

from app.config import get_settings
from app.database import SessionLocal
from app.services.ro_ingestion import ROIngestionService
from app.services.shopware_client import ShopwareClient

logger = logging.getLogger(__name__)


async def poll_once() -> int:
    settings = get_settings()
    client = ShopwareClient(settings)
    payloads = await client.fetch_repair_orders_needing_estimate()
    db = SessionLocal()
    try:
        orders = ROIngestionService().sync_batch(db, payloads)
        logger.info("Synced %s repair orders from Shop-Ware", len(orders))
        return len(orders)
    finally:
        db.close()


async def run_loop(interval: int) -> None:
    while True:
        try:
            await poll_once()
        except Exception:
            logger.exception("Shop-Ware poll failed")
        await asyncio.sleep(interval)


def main() -> None:
    logging.basicConfig(level=get_settings().log_level)
    parser = argparse.ArgumentParser(description="Poll Shop-Ware for repair orders")
    parser.add_argument("--loop", action="store_true", help="Run continuously")
    args = parser.parse_args()

    if args.loop:
        interval = get_settings().poll_interval_seconds
        logger.info("Starting Shop-Ware poller (interval=%ss)", interval)
        asyncio.run(run_loop(interval))
    else:
        count = asyncio.run(poll_once())
        print(f"Synced {count} repair order(s)")


if __name__ == "__main__":
    main()
