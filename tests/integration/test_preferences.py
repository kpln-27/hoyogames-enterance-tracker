from datetime import timedelta
from unittest.mock import AsyncMock

import pytest

from app.core.exceptions import InputError
from app.database.engine import database
from app.database.models import now
from app.database.repositories import reminders
from app.scheduler.reminders import deliver
from app.services.preferences import change_language, language_for, save_uid, uid_for


async def test_uid_restart(service):
    s = service.sessions
    await save_uid(s, 1, "700123456")
    await change_language(s, 1, "ru")
    await reminders.set_zone(s, 1, "UTC")
    engine, sessions = database(service.collector.settings.database_url)
    try:
        assert await uid_for(sessions, 1) == "700123456"
        assert await language_for(sessions, 1) == "ru"
        assert await uid_for(sessions, 2) is None
        assert await language_for(sessions, 2) == "en"
        with pytest.raises(InputError):
            await save_uid(sessions, 1, "invalid")
        await save_uid(sessions, 1, "1234567890")
        assert await uid_for(sessions, 1) == "1234567890"
        await save_uid(sessions, 1, None)
        assert await uid_for(sessions, 1) is None
        assert await language_for(sessions, 1) == "ru"
    finally:
        await engine.dispose()


async def test_personal_reminders(service):
    s = service.sessions
    await change_language(s, 1, "ru")
    for tid in (1, 2):
        await reminders.configure(s, tid, 15, now() - timedelta(seconds=5))
    bot = AsyncMock()
    await deliver(service.collector, bot)
    messages = dict(call.args for call in bot.send_message.await_args_list)
    assert "Смена игровых суток" in messages[1]
    assert "Daily reset" in messages[2]
