from datetime import datetime

import pytest

from app.core.exceptions import InputError
from app.database.repositories import reminders
from app.services.reminders import (
    change_zone,
    choose_server,
    local,
    next_due,
    next_reset,
    settings,
)


@pytest.mark.parametrize(
    ("server", "hour", "msk"),
    [
        ("Europe", 3, "06:00"),
        ("America", 9, "12:00"),
        ("Asia", 20, "23:00"),
        ("TW, HK, MO", 20, "23:00"),
    ],
)
def test_reset_by_region(server, hour, msk):
    stamp = datetime(2026, 1, 1)
    reset = next_reset(stamp, server)
    assert reset.hour == hour
    assert local(reset, "Europe/Moscow").endswith(msk)
    assert next_due(stamp, 30, server) == datetime(2026, 1, 1, hour - 1, 30)
    assert next_reset(reset, server).day == 2


async def test_preferences(service):
    s = service.sessions
    await settings(s, 1, "UTC", 30)
    await change_zone(s, 1, "Asia/Tokyo")
    await choose_server(s, 1, "TW, HK, MO")
    assert (await reminders.get(s, 1)).due_at.hour == 19
    assert "Asia/Tokyo" in await settings(s, 1, "UTC", 0)
    assert await reminders.server_for(s, 1) == "TW, HK, MO"
    assert await reminders.server_for(s, 2) == "Europe"
    assert await reminders.get(s, 1) is None
    with pytest.raises(InputError):
        await change_zone(s, 1, "../invalid")
    with pytest.raises(InputError):
        await choose_server(s, 1, "unknown")


def test_dst():
    assert local(datetime(2026, 1, 1, 9), "America/New_York").endswith("04:00")
    assert local(datetime(2026, 7, 1, 9), "America/New_York").endswith("05:00")
