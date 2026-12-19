from aiogram.fsm.state import State, StatesGroup

from app.bot.keyboards import buttons
from app.core.exceptions import InputError
from app.services.reminders import (
    LABELS,
    SERVERS,
    change_zone,
    choose_server,
    parse_time,
    settings,
)


async def server_menu(message, tid, service, args, zone):
    if not args:
        return await message.answer(
            "Выберите сервер для напоминаний. Ежедневный сброс в 04:00 по серверу. Интервал до сброса сохранится.",
            reply_markup=buttons(
                *[
                    (f"{name} · UTC{SERVERS[key]:+d}", f"server:{key}")
                    for key, name in LABELS.items()
                ],
                ("Назад", "notify"),
            ),
        )
    await choose_server(service.sessions, tid, " ".join(args))
    await message.answer(
        await settings(service.sessions, tid, zone), reply_markup=options
    )


async def timezone_menu(message, tid, service, args, zone):
    if not args:
        return await message.answer(
            f"Текущий часовой пояс — {zone}. Выберите вариант или отправьте /timezone и название зоны IANA, например /timezone Asia/Tokyo.",
            reply_markup=buttons(
                *[
                    (name, "timezone:" + name)
                    for name in (
                        "UTC",
                        "Europe/Moscow",
                        "Europe/Berlin",
                        "Asia/Tokyo",
                        "Asia/Shanghai",
                        "America/New_York",
                        "America/Los_Angeles",
                    )
                ],
                ("Назад", "notify"),
            ),
        )
    await change_zone(service.sessions, tid, " ".join(args))
    await message.answer(
        await settings(service.sessions, tid, zone), reply_markup=options
    )


class Notify(StatesGroup):
    time = State()


options = buttons(
    ("🌐 Выбрать сервер", "server"),
    ("Часовой пояс", "timezone"),
    ("За 15 минут", "notify:15"),
    ("За 30 минут", "notify:30"),
    ("За 1 час", "notify:60"),
    ("За 2 часа", "notify:120"),
    ("Указать время", "notify:custom"),
    ("Выключить", "notify:off"),
    ("Главное меню", "start"),
)


async def notify(message, tid, service, state, args, zone, manual=False):
    choice = None
    if len(args) > 1:
        raise InputError("Откройте настройки через /notify.")
    if args:
        arg = args[0]
        if manual or ":" in arg:
            choice = parse_time(arg)
        elif arg == "custom":
            await state.set_state(Notify.time)
            return await message.answer(
                "Введите время выбранного сервера в формате ЧЧ:ММ. Например, 03:30 — за 30 минут до сброса.",
                reply_markup=buttons(("Отмена", "notify")),
            )
        elif arg == "off":
            choice = 0
        elif arg in ("15", "30", "60", "120"):
            choice = int(arg)
        else:
            raise InputError("Используйте /notify, /notify 03:30 или /notify off.")
    await state.clear()
    await message.answer(
        await settings(service.sessions, tid, zone, choice), reply_markup=options
    )
