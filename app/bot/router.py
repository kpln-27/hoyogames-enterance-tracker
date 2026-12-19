from html import escape

from aiogram import Dispatcher, F
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiogram.types import CallbackQuery

from app.bot import keyboards as kb
from app.bot import messages as msg
from app.bot.handlers.add import add
from app.bot.handlers.check import check
from app.bot.handlers.games import games_menu
from app.bot.handlers.history import history
from app.bot.handlers.list import choose
from app.bot.handlers.notify import Notify, notify, server_menu, timezone_menu
from app.bot.handlers.remove import remove
from app.bot.handlers.start import languages, start, uid_menu
from app.bot.middlewares import Guard
from app.bot.states import Add
from app.core.exceptions import InputError
from app.core.i18n import tr
from app.services.reminders import personal_zone


async def route(event, state, service, zone):
    tid = event.from_user.id
    zone = await personal_zone(service.sessions, tid, zone)
    callback = isinstance(event, CallbackQuery)
    message = event.message if callback else event
    if callback:
        action, *args = event.data.split(":")
    elif message.text.startswith("/"):
        head, *args = message.text.split()
        action = head[1:].split("@")[0].lower()
        if action in ("confirm", "list") and args:
            raise InputError("Choose a profile using /list.")
    elif await state.get_state() == Add.uid.state:
        return await uid_menu(message, tid, service, state, [], value=message.text)
    elif await state.get_state() == Add.zone.state:
        await timezone_menu(message, tid, service, [message.text.strip()], zone)
        return await state.clear()
    elif await state.get_state() == Notify.time.state:
        return await notify(
            message, tid, service, state, [message.text.strip()], zone, manual=True
        )
    elif await state.get_state() == Add.reference.state:
        key = (await state.get_data())["game"]
        return await add(message, tid, service, state, [key, message.text], zone)
    else:
        return await start(message, service, tid)
    await state.clear()
    if action == "games":
        return await games_menu(message, tid, service, args)
    if action in (
        "list",
        "add",
        "check",
        "history",
        "remove",
        "confirm",
        "uid",
    ) and not await service.visible_games(tid):
        return await games_menu(message, tid, service, [])
    if action == "language":
        return await languages(message, tid, service, args)
    if action == "uid":
        return await uid_menu(message, tid, service, state, args if callback else [])
    if action == "identity":
        return await message.answer(
            tr("Your Telegram ID: <code>{tid}</code>", tid=tid),
            reply_markup=kb.menu(bool(await service.visible_games(tid))),
        )
    if action == "customzone":
        await state.set_state(Add.zone)
        return await message.answer(
            tr("Enter an IANA time zone, for example Asia/Tokyo."),
            reply_markup=kb.buttons(("Cancel", "timezone")),
        )
    if action == "timezone":
        return await timezone_menu(message, tid, service, args, zone)
    if action == "server":
        return await server_menu(message, tid, service, args, zone)
    if action == "notify":
        return await notify(message, tid, service, state, args, zone)
    if action == "add":
        return await add(message, tid, service, state, args, zone)
    if action not in ("check", "list", "history", "remove", "confirm"):
        return await start(message, service, tid, action == "help")
    if not args:
        return await choose(message, tid, service, action)
    if (
        not args[0].isascii()
        or not args[0].isdigit()
        or len(args[0]) > 18
        or len(args) > (2 if action == "history" else 1)
    ):
        raise InputError("Enter a subscription number from /list.")
    pid = int(args[0])
    if action == "list":
        p = await service.get(tid, pid)
        return await message.answer(escape(msg.title(p)), reply_markup=kb.actions(pid))
    if action == "check":
        return await check(message, tid, service, pid, zone)
    if action == "history":
        return await history(
            message, tid, service, pid, args[1] if len(args) > 1 else "7"
        )
    return await remove(message, tid, service, pid, callback and action == "confirm")


def dispatcher():
    dp = Dispatcher(events_isolation=SimpleEventIsolation())
    guard = Guard()
    dp.message.middleware(guard)
    dp.callback_query.middleware(guard)
    dp.message.register(route, F.text)
    dp.callback_query.register(route, F.data)
    return dp
