from app.bot import keyboards as kb
from app.bot.states import Add
from app.core.games import GAMES
from app.core.i18n import language, tr
from app.services.preferences import change_language, save_uid, saved_uids, uid_for

INTRO = {
    "en": "<b>HoYoLAB Tracker</b>\n\nChoose a server and set a reminder for the daily reset at 04:00 server time.\n\nUse Games to choose which statistics to display. Never send account credentials here.",
    "ru": "<b>HoYoLAB Tracker</b>\n\nВыберите сервер и настройте напоминание о сбросе в 04:00 по серверу.\n\nВ разделе «Игры» можно выбрать отображаемую статистику. Не отправляйте сюда данные для входа.",
}
HELP = {
    "en": "Use My profiles to select a subscription, then Update to check it. My UID stores a separate personal game ID. Detection time may differ from login time. An unchanged count does not rule out a login. Never send passwords or cookies.",
    "ru": "Нажмите «Мои профили», выберите подписку и нажмите «Обновить». «Мой UID» хранит личный игровой идентификатор отдельно. Время обнаружения может отличаться от времени входа. Неизменившийся счётчик не исключает вход. Не отправляйте пароли и cookies.",
}


async def start(message, service, tid, help_requested=False):
    lang = language.get()
    text = INTRO[lang]
    uids = await saved_uids(service.sessions, tid)
    visible = await service.visible_games(tid)
    if visible:
        text += "\n\n" + " · ".join(sorted(visible))
    for key, uid in uids.items():
        if GAMES.get(key) in visible:
            text += f"\n{GAMES[key]} UID: <code>{uid}</code>"
    if help_requested:
        text += "\n\n" + HELP[lang]
    await message.answer(text, reply_markup=kb.menu(visible))


async def languages(message, tid, service, args):
    if not args:
        return await message.answer(
            tr("Select a language"),
            reply_markup=kb.buttons(
                ("English", "language:en"),
                ("Русский", "language:ru"),
                ("Main menu", "start"),
            ),
        )
    await change_language(service.sessions, tid, args[0])
    language.set(args[0])
    await start(message, service, tid)


async def uid_menu(message, tid, service, state, args, value=None):
    visible = await service.visible_games(tid)
    key = (
        (await state.get_data()).get("uid_game")
        if value is not None
        else (args[0] if args else None)
    )
    if GAMES.get(key) not in visible:
        return await message.answer(
            tr("Choose a game for your UID."),
            reply_markup=kb.buttons(
                *[
                    (name, f"uid:{code}")
                    for code, name in GAMES.items()
                    if name in visible
                ],
                ("Main menu", "start"),
            ),
        )
    args = args[1:]
    if value is not None:
        await save_uid(service.sessions, tid, value.strip(), key)
        await state.clear()
    elif args == ["edit"]:
        await state.set_state(Add.uid)
        await state.update_data(uid_game=key)
        return await message.answer(
            tr("Enter a 9 or 10 digit game UID."),
            reply_markup=kb.buttons(("Cancel", f"uid:{key}")),
        )
    elif args == ["forget"]:
        return await message.answer(
            tr("Forget your saved UID?"),
            reply_markup=kb.buttons(
                ("Yes, remove", f"uid:{key}:confirm"), ("Cancel", f"uid:{key}")
            ),
        )
    elif args == ["confirm"]:
        await save_uid(service.sessions, tid, None, key)
    uid = await uid_for(service.sessions, tid, key)
    options = [("Change UID" if uid else "Save UID", f"uid:{key}:edit")]
    if uid:
        options.append(("Forget UID", f"uid:{key}:forget"))
    text = f"UID: <code>{uid}</code>" if uid else tr("No UID saved.")
    await message.answer(
        GAMES[key]
        + "\n"
        + text
        + "\n"
        + tr(
            "Personal reference only. HoYoLAB activity cannot be checked by game UID."
        ),
        reply_markup=kb.buttons(*options, ("Main menu", "start")),
    )
