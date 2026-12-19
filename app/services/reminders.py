import re
from datetime import UTC, timedelta
from functools import cache
from zoneinfo import ZoneInfo, available_timezones

from app.core.exceptions import InputError
from app.core.game_clock import OFFSETS
from app.database.models import now
from app.database.repositories import reminders

RESET = 4
SERVERS = OFFSETS["Genshin Impact"]
LABELS = {
    "Europe": "Европа",
    "Asia": "Азия",
    "America": "Америка",
    "TW, HK, MO": "TW, HK, MO",
}


def parse_time(value):
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        raise InputError("Введите время сервера в формате ЧЧ:ММ, например 03:30.")
    hour, minute = map(int, value.split(":"))
    minutes = ((RESET - hour) * 60 - minute) % 1440
    if not minutes:
        raise InputError("В 04:00 уже происходит сброс. Выберите другое время.")
    return minutes


def next_due(stamp, minutes, server="Europe"):
    if not 1 <= minutes < 1440:
        raise InputError("Выберите время предупреждения до сброса.")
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
            "Неизвестный часовой пояс. Пример команды — /timezone Asia/Tokyo или /timezone UTC."
        )
    await reminders.set_zone(sessions, tid, zone)


def description(server, zone):

    offset = SERVERS[server]
    reset = next_reset(now(), server)
    return f"{LABELS[server]} · UTC{offset:+d}\nСброс в 04:00 по серверу.\nБлижайший сброс — {local(reset, zone)} ({zone})."


async def choose_server(sessions, tid, server):
    if server not in SERVERS:
        raise InputError("Выберите сервер через /server.")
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
        + "\nНапоминание приходит независимо от игровой активности.\n"
    )
    if not item:
        return text + "🔕 Уведомления выключены."
    when = item.due_at + timedelta(hours=SERVERS[server])
    return (
        text
        + f"🔔 Ежедневно в {when:%H:%M} по серверу.\nБлижайшее напоминание — {local(item.due_at, zone)} ({zone})."
    )
