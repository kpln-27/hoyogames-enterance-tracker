from datetime import timedelta
from unittest.mock import AsyncMock

from app.database.models import now
from app.database.repositories import reminders
from app.scheduler.jobs import sweep
from app.scheduler.reminders import deliver


async def test_filter(service):
    a, _, _ = await service.add(1, "123")
    await service.add(2, "123")
    await service.add(2, "456")
    collector = service.collector
    collector.settings.allowed_telegram_ids = frozenset({1})
    collector.collect = AsyncMock()
    await sweep(collector)
    collector.collect.assert_awaited_once_with(a.id)
    bot = AsyncMock()
    await reminders.configure(service.sessions, 2, 30, now() - timedelta(seconds=5))
    await deliver(collector, bot)
    bot.send_message.assert_not_awaited()
    assert (await reminders.get(service.sessions, 2)).due_at > now()
