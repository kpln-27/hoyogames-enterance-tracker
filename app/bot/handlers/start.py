from app.bot import keyboards as kb
from app.bot.states import Add
from app.core.i18n import language, tr
from app.services.preferences import change_language, save_uid, uid_for

INTRO = {
    "en": "<b>Genshin Impact · HoYoLAB Tracker</b>\n\nChoose a server and set a reminder for the daily reset at 04:00 server time.\n\nHoYoLAB currently requires sign-in for statistics. You can save profiles, but activity checks are unavailable.",
    "ru": "<b>Genshin Impact · HoYoLAB Tracker</b>\n\nВыберите сервер и настройте напоминание о сбросе в 04:00 по серверу.\n\nHoYoLAB требует вход для просмотра статистики. Можно сохранить профиль, но проверить активность пока нельзя.",
}
HELP = {
    "en": "Use My profiles to select a subscription, then Update to check it. My UID stores a separate personal game ID. Detection time may differ from login time. An unchanged count does not rule out a login. Never send passwords or cookies.",
    "ru": "Нажмите «Мои профили», выберите подписку и нажмите «Обновить». «Мой UID» хранит личный игровой идентификатор отдельно. Время обнаружения может отличаться от времени входа. Неизменившийся счётчик не исключает вход. Не отправляйте пароли и cookies.",
}


async def start(message, service, tid, help_requested=False):
    lang = language.get()
    text = INTRO[lang]
    uid = await uid_for(service.sessions, tid)
    if uid:
        text += f"\n\nUID: <code>{uid}</code>"
    if help_requested:
        text += "\n\n" + HELP[lang]
    await message.answer(text, reply_markup=kb.menu())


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
    if value is not None:
        await save_uid(service.sessions, tid, value.strip())
        await state.clear()
    elif args == ["edit"]:
        await state.set_state(Add.uid)
        return await message.answer(
            tr("Enter a 9 or 10 digit game UID."),
            reply_markup=kb.buttons(("Cancel", "uid")),
        )
    elif args == ["forget"]:
        return await message.answer(
            tr("Forget your saved UID?"),
            reply_markup=kb.buttons(("Yes, remove", "uid:confirm"), ("Cancel", "uid")),
        )
    elif args == ["confirm"]:
        await save_uid(service.sessions, tid, None)
    uid = await uid_for(service.sessions, tid)
    options = [("Change UID" if uid else "Save UID", "uid:edit")]
    if uid:
        options.append(("Forget UID", "uid:forget"))
    text = f"UID: <code>{uid}</code>" if uid else tr("No UID saved.")
    await message.answer(
        text
        + "\n"
        + tr(
            "Personal reference only. HoYoLAB activity cannot be checked by game UID."
        ),
        reply_markup=kb.buttons(*options, ("Main menu", "start")),
    )
