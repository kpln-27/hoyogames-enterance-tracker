import asyncio
from datetime import UTC, datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from .jobs import sweep
from .reminders import deliver


async def run(collector):
    task = asyncio.current_task()
    collector.jobs.add(task)
    try:
        await sweep(collector)
    finally:
        collector.jobs.discard(task)


def schedule(collector, bot=None):
    scheduler = AsyncIOScheduler(timezone=UTC)
    scheduler.add_job(
        run,
        "interval",
        minutes=collector.settings.check_interval_minutes,
        args=[collector],
        next_run_time=datetime.now(UTC),
        coalesce=True,
        max_instances=1,
    )
    if bot is not None:
        scheduler.add_job(
            deliver,
            "cron",
            second=0,
            args=[collector, bot],
            coalesce=True,
            max_instances=1,
            misfire_grace_time=55,
            next_run_time=datetime.now(UTC),
        )
    scheduler.start()
    return scheduler


async def shutdown(scheduler, collector):
    scheduler.pause()
    await asyncio.sleep(0)
    if collector.jobs:
        await asyncio.gather(*collector.jobs, return_exceptions=True)
    scheduler.shutdown(wait=False)
    await asyncio.sleep(0)
