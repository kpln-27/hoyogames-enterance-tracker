from datetime import datetime, timedelta
from unittest.mock import AsyncMock

import pytest

from app.core.exceptions import InputError
from app.database.repositories import reminders
from app.scheduler import reminders as jobs
from app.services.reminders import next_due, parse_time, settings


@pytest.mark.parametrize("invalid", ["04:00", "03:60", "24:00", "1", "-1:00"])
def test_invalid(invalid):
    with pytest.raises(InputError):
        parse_time(invalid)


def test_times():
    midnight = datetime(2026, 1, 1)
    assert next_due(midnight, parse_time("03:30")) == datetime(2026, 1, 1, 2, 30)
    assert next_due(midnight, parse_time("23:45")) == datetime(2026, 1, 1, 22, 45)
    assert next_due(midnight, parse_time("00:10")) == datetime(2026, 1, 1, 23, 10)
    assert next_due(datetime(2026, 1, 1, 3), 15) == datetime(2026, 1, 2, 2, 45)


async def test_delivery(service, monkeypatch):
    s = service.sessions
    bot = AsyncMock()
    due = datetime(2026, 12, 19, 2, 30)
    monkeypatch.setattr(jobs, "now", lambda: due)
    await reminders.configure(s, 7, 30, due)
    await reminders.configure(s, 8, 31, due - timedelta(minutes=1))
    await settings(s, 8, "Europe/Moscow", 0)
    await reminders.configure(s, 9, 40, due - timedelta(minutes=10))
    await jobs.deliver(service.collector, bot)
    await jobs.deliver(service.collector, bot)
    bot.send_message.assert_awaited_once()
    tid, text = bot.send_message.call_args.args
    assert tid == 7 and "06:00" in text
    assert (await reminders.get(s, 7)).due_at == due + timedelta(days=1)
    assert (await reminders.get(s, 9)).due_at > due
    assert await reminders.get(s, 8) is None
