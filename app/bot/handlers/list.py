from app.bot import keyboards as kb
from app.bot import messages as msg


async def choose(message, tid, service, action):
    items = await service.list(tid)
    if not items:
        return await message.answer("У вас пока нет подписок.", reply_markup=kb.menu)
    for i in range(0, len(items), 50):
        await message.answer(
            "Выберите профиль",
            reply_markup=kb.buttons(
                *[(msg.title(p), f"{action}:{p.id}") for p in items[i : i + 50]],
                ("Главное меню", "start"),
            ),
        )
