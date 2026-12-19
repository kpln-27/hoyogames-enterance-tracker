import asyncio
import logging

from app.database.repositories.profiles import ids


async def sweep(collector):
    async with collector.sessions() as s:
        pending = iter(await ids(s, collector.settings.allowed_telegram_ids))

    async def worker():
        for pid in pending:
            try:
                await collector.collect(pid)
            except Exception as exc:  # noqa: BLE001 - isolate independent requests
                logging.getLogger(__name__).error(
                    "Collection failed: %s", type(exc).__name__
                )

    await asyncio.gather(
        *(worker() for _ in range(collector.settings.max_concurrent_requests))
    )
