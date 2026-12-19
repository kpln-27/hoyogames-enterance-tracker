from app.bot import keyboards as kb
from app.bot.states import Add
from app.core.exceptions import InputError
from app.core.games import GAMES
from app.core.i18n import tr


async def add(message, tid, service, state, args, zone):
    visible = await service.visible_games(tid)
    if not args:
        return await message.answer(
            tr("Choose a game."),
            reply_markup=kb.buttons(
                *[
                    (name, f"add:{key}")
                    for key, name in GAMES.items()
                    if name in visible
                ],
                ("Cancel", "start"),
            ),
        )
    key = args[0] if args[0] in GAMES else "genshin"
    if args[0] in GAMES:
        args = args[1:]
    if GAMES[key] not in visible:
        raise InputError("Enable this game in Games first.")
    if not args:
        await state.set_state(Add.reference)
        await state.update_data(game=key)
        return await message.answer(
            GAMES[key]
            + "\n"
            + tr("Send a HoYoLAB profile URL or a numeric HoYoLAB ID."),
            reply_markup=kb.buttons(("Cancel", "start")),
        )
    report = await service.add(tid, " ".join(args), key)
    await state.clear()
    await message.answer(
        tr("Subscription saved.")
        + f"\n{report[0].game} · HoYoLAB: {report[0].hoyolab_id}\n"
        + tr("No request sent. Select Update to check statistics."),
        reply_markup=kb.actions(report[0].id),
    )
