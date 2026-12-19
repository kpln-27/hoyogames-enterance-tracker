from app.bot import keyboards as kb
from app.bot import messages as msg
from app.bot.states import Add


async def add(message, tid, service, state, args, zone):
    if not args:
        await state.set_state(Add.reference)
        return await message.answer(
            "Пришлите ссылку на профиль HoYoLAB или ID HoYoLAB. Игровой UID не подходит. Пока доступно только сохранение ссылки.",
            reply_markup=kb.buttons(("Отмена", "start")),
        )
    report = await service.add(tid, " ".join(args))
    await state.clear()
    await message.answer(
        "Подписка сохранена.\n" + msg.render(report, zone),
        reply_markup=kb.actions(report[0].id),
    )
