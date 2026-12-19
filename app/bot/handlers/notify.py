from aiogram.fsm.state import State, StatesGroup

from app.bot.keyboards import buttons
from app.core.exceptions import InputError
from app.core.i18n import tr
from app.services.reminders import (
    SERVERS,
    change_zone,
    choose_server,
    parse_time,
    settings,
)


async def server_menu(message, tid, service, args, zone):
    if not args:
        return await message.answer(
            tr(
                "Choose a server for reminders. Daily reset is at 04:00 server time. Your reminder lead time will stay the same."
            ),
            reply_markup=buttons(
                *[
                    (f"{key} · UTC{SERVERS[key]:+d}", f"server:{key}")
                    for key in SERVERS
                ],
                ("Back", "notify"),
            ),
        )
    await choose_server(service.sessions, tid, " ".join(args))
    await message.answer(
        await settings(service.sessions, tid, zone), reply_markup=options()
    )


async def timezone_menu(message, tid, service, args, zone):
    if not args:
        return await message.answer(
            tr("Current time zone: {zone}. Choose a time zone below.", zone=zone),
            reply_markup=buttons(
                *[
                    (name, "timezone:" + name)
                    for name in (
                        "UTC",
                        "Europe/Berlin",
                        "Asia/Tokyo",
                        "Asia/Shanghai",
                        "America/New_York",
                        "America/Los_Angeles",
                    )
                ],
                ("Other time zone", "customzone"),
                ("Back", "notify"),
            ),
        )
    await change_zone(service.sessions, tid, " ".join(args))
    await message.answer(
        await settings(service.sessions, tid, zone), reply_markup=options()
    )


class Notify(StatesGroup):
    time = State()


def options():
    return buttons(
        ("🌐 Choose server", "server"),
        ("Time zone", "timezone"),
        ("15 minutes before reset", "notify:15"),
        ("30 minutes before reset", "notify:30"),
        ("1 hour before reset", "notify:60"),
        ("2 hours before reset", "notify:120"),
        ("Set custom time", "notify:custom"),
        ("Turn off reminders", "notify:off"),
        ("Main menu", "start"),
    )


async def notify(message, tid, service, state, args, zone, manual=False):
    choice = None
    if len(args) > 1:
        raise InputError("Use /notify to open reminder settings.")
    if args:
        arg = args[0]
        if manual or ":" in arg:
            choice = parse_time(arg)
        elif arg == "custom":
            await state.set_state(Notify.time)
            return await message.answer(
                tr(
                    "Enter the time on your selected server in HH:MM format. For example, 03:30 is 30 minutes before reset."
                ),
                reply_markup=buttons(("Cancel", "notify")),
            )
        elif arg == "off":
            choice = 0
        elif arg in ("15", "30", "60", "120"):
            choice = int(arg)
        else:
            raise InputError("Use /notify, /notify 03:30 or /notify off.")
    await state.clear()
    await message.answer(
        await settings(service.sessions, tid, zone, choice), reply_markup=options()
    )
