import asyncio
from datetime import UTC, datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core.schedule import check_times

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
    if collector.settings.hoyolab_auth_enabled:
        for clock in check_times(collector.settings.stats_check_times_utc):
            hour, minute = map(int, clock.split(":"))
            scheduler.add_job(
                run,
                "cron",
                hour=hour,
                minute=minute,
                second=0,
                id="stats-" + clock,
                args=[collector],
                coalesce=True,
                max_instances=1,
                misfire_grace_time=30,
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
