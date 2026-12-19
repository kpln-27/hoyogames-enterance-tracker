import asyncio
import logging

from app.core.batch import Batch, current_batch
from app.database.models import now
from app.database.repositories.profiles import groups


async def sweep(collector):
    if getattr(collector.provider, "enabled", True) is False:
        return
    async with collector.sessions() as s:
        pending = iter(await groups(s, collector.settings.allowed_telegram_ids))

    async def worker():
        for group in pending:
            token = current_batch.set(Batch(now()))
            try:
                for pid in group:
                    if getattr(collector.provider, "enabled", True) is False:
                        return
                    try:
                        await collector.collect(pid)
                    except Exception as exc:  # noqa: BLE001 - keep other subscriptions running
                        logging.getLogger(__name__).error(
                            "Collection failed: %s", type(exc).__name__
                        )
            finally:
                current_batch.reset(token)

    await asyncio.gather(
        *(worker() for _ in range(collector.settings.max_concurrent_requests))
    )
