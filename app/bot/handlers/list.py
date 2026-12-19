from app.bot import keyboards as kb
from app.bot import messages as msg
from app.core.i18n import tr


async def choose(message, tid, service, action):
    items = await service.list(tid)
    if not items:
        return await message.answer(
            tr("You have no subscriptions yet."), reply_markup=kb.menu()
        )
    for i in range(0, len(items), 50):
        await message.answer(
            tr("Choose a profile"),
            reply_markup=kb.buttons(
                *[(msg.title(p), f"{action}:{p.id}") for p in items[i : i + 50]],
                ("Main menu", "start"),
            ),
        )
