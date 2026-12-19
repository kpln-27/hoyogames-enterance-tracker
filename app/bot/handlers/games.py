from app.bot.keyboards import buttons
from app.core.i18n import tr
from app.services.profiles import GAMES


async def games_menu(message, tid, service, args):
    if len(args) == 2 and args[0] in GAMES and args[1] in ("on", "off"):
        await service.show_game(tid, args[0], args[1] == "on")
    visible = await service.visible_games(tid)
    controls = []
    for key, name in GAMES.items():
        enabled = name in visible
        label = tr("Hide") if enabled else tr("Show")
        controls.append(
            (f"{label} · {name}", f"games:{key}:{'off' if enabled else 'on'}")
        )
    await message.answer(
        tr(
            "Choose which games to show. Hiding a game pauses your scheduled checks and keeps saved data. Reset reminders are separate."
        ),
        reply_markup=buttons(*controls, ("Main menu", "start")),
    )
