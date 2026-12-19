import re
from datetime import UTC, timedelta
from functools import cache
from zoneinfo import ZoneInfo, available_timezones

from app.core.exceptions import InputError
from app.core.game_clock import OFFSETS
from app.core.i18n import tr
from app.database.models import now
from app.database.repositories import reminders

RESET = 4
SERVERS = OFFSETS["Genshin Impact"]


def parse_time(value):
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        raise InputError("Enter server time in HH:MM format, for example 03:30.")
    hour, minute = map(int, value.split(":"))
    minutes = ((RESET - hour) * 60 - minute) % 1440
    if not minutes:
        raise InputError("Daily reset happens at 04:00. Choose a different time.")
    return minutes


def next_due(stamp, minutes, server="Europe"):
    if not 1 <= minutes < 1440:
        raise InputError("Choose a reminder time before reset.")
    lead = timedelta(minutes=minutes)
    return next_reset(stamp + lead, server) - lead


def next_reset(stamp, server):
    reset = stamp.replace(
        hour=(RESET - SERVERS[server]) % 24, minute=0, second=0, microsecond=0
    )
    return reset if reset > stamp else reset + timedelta(days=1)


def local(stamp, zone):
    return stamp.replace(tzinfo=UTC).astimezone(ZoneInfo(zone)).strftime("%d.%m %H:%M")


@cache
def zones():
    return available_timezones()


async def personal_zone(sessions, tid, default):
    return await reminders.zone_for(sessions, tid, default)


async def change_zone(sessions, tid, zone):
    if zone not in zones():
        raise InputError(
            "Unknown time zone. Try /timezone Asia/Tokyo or /timezone UTC."
        )
    await reminders.set_zone(sessions, tid, zone)


def description(server, zone):

    offset = SERVERS[server]
    reset = next_reset(now(), server)
    return f"{server} · UTC{offset:+d}\n{tr('Daily reset at 04:00 server time.')}\n{tr('Next reset')}: {local(reset, zone)} ({zone})."


async def choose_server(sessions, tid, server):
    if server not in SERVERS:
        raise InputError("Choose a server using /server.")
    async with sessions.begin() as s:
        item = await reminders.set_server(s, tid, server)
        if item:
            item.due_at = next_due(now(), item.minutes_before, server)


async def settings(sessions, tid, zone, choice=None):
    server = await reminders.server_for(sessions, tid)
    if choice is not None:
        await reminders.configure(
            sessions,
            tid,
            choice or None,
            next_due(now(), choice, server) if choice else None,
        )
    item = await reminders.get(sessions, tid)
    zone = await personal_zone(sessions, tid, zone)
    text = (
        description(server, zone)
        + "\n"
        + tr("Reminders are independent of game activity.")
        + "\n"
    )
    if not item:
        return text + tr("🔕 Reminders are off.")
    when = item.due_at + timedelta(hours=SERVERS[server])
    return (
        text
        + tr("🔔 Daily at {time} server time.", time=when.strftime("%H:%M"))
        + f"\n{tr('Next reminder')}: {local(item.due_at, zone)} ({zone})."
    )
