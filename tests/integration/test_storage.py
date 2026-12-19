import asyncio
from datetime import UTC

import pytest
from sqlalchemy import select

from app.bot.messages import render
from app.core.enums import Status as S
from app.core.exceptions import InputError, SourceError
from app.database.engine import database
from app.database.models import CheckLog, Snapshot, now
from app.providers.hoyolab.provider import HoyolabProvider
from app.scheduler.jobs import sweep
from app.scheduler.manager import schedule
from app.services.collection import Collector
from app.services.profiles import Profiles


async def test_share(service):
    a, b = await asyncio.gather(
        service.add(1, "123"),
        service.add(2, "https://www.hoyolab.com/accountCenter/postList?id=123"),
    )
    pid = a[0].id
    assert pid == b[0].id and service.collector.provider.calls == 0
    a, b = await asyncio.gather(
        service.report(1, pid, refresh=True), service.report(2, pid, refresh=True)
    )
    assert service.collector.provider.calls == 1
    assert a[2][0][1].status == S.INSUFFICIENT_DATA
    assert "&lt;Alice&gt;" in render(a, "UTC")
    with pytest.raises(InputError):
        await service.report(3, pid)
    with pytest.raises(InputError):
        await service.remove(3, pid)
    await service.remove(1, pid)
    assert not await service.list(1)
    assert (await service.get(2, pid)).nickname == "<Alice>"
    await service.remove(2, pid)
    await sweep(service.collector)
    assert service.collector.provider.calls == 1
    assert (await service.add(1, "456"))[0].id != pid


async def test_restart(service):
    p, _, _ = await service.add(1, "123")
    c = service.collector
    await service.report(1, p.id, refresh=True)
    engine, sessions = database(c.settings.database_url)
    try:
        restored = Profiles(Collector(sessions, c.provider, c.settings))
        _, last, days = await restored.report(1, p.id, 30)
        assert last.active_days == 5 and len(days) == 1
        await sweep(restored.collector)
        assert c.provider.calls == 1
    finally:
        await engine.dispose()


@pytest.mark.parametrize(
    "status", [S.PROFILE_PRIVATE, S.SOURCE_UNAVAILABLE, S.PROFILE_NOT_FOUND]
)
async def test_failure(service, status):
    service.collector.provider.error = SourceError(status)
    await service.add(1, "123")
    p, last, days = await service.report(1, 1, refresh=True)
    assert last is None and days[0][1].status == status
    assert p.next_attempt > p.last_checked_at
    async with service.sessions() as s:
        assert await s.scalar(select(Snapshot)) is None
        assert (await s.scalar(select(CheckLog))).status == status


async def test_scheduler(service):
    c = service.collector
    await service.add(1, "123")
    await service.report(1, 1, refresh=True)
    c.provider.error = SourceError(code="429", retry_after=200)
    c.settings.cache_ttl_seconds = 1
    await asyncio.sleep(1.05)
    c.settings.hoyolab_auth_enabled = True
    c.settings.stats_check_times_utc = "03:10"
    scheduler = schedule(c)
    assert c.provider.calls == 1

    scheduler.modify_job("stats-03:10", next_run_time=now().replace(tzinfo=UTC))
    try:
        async with asyncio.timeout(5):
            while not c.pause_until:
                await asyncio.sleep(0.05)
        await sweep(c)
        assert c.provider.calls == 2
        p, last, days = await service.report(1, 1)
        assert last.active_days == 5 and days[-1][1].status == S.SOURCE_UNAVAILABLE
        assert (p.next_attempt - p.last_checked_at).total_seconds() >= 200
    finally:
        scheduler.shutdown()
        await asyncio.sleep(0)


async def test_production(service):
    service.collector.provider = HoyolabProvider()
    await service.add(1, "123")
    p, last, _ = await service.report(1, 1, refresh=True)
    assert last is None and p.availability_status == S.SOURCE_UNAVAILABLE
