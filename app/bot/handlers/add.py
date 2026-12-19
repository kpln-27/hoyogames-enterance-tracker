from app.bot import keyboards as kb
from app.bot import messages as msg
from app.bot.states import Add
from app.core.i18n import tr


async def add(message, tid, service, state, args, zone):
    if not args:
        await state.set_state(Add.reference)
        return await message.answer(
            tr(
                "Send a HoYoLAB profile URL or a numeric HoYoLAB ID. Use My UID to store a game UID separately."
            ),
            reply_markup=kb.buttons(("Cancel", "start")),
        )
    report = await service.add(tid, " ".join(args))
    await state.clear()
    await message.answer(
        tr("Subscription saved.") + "\n" + msg.render(report, zone),
        reply_markup=kb.actions(report[0].id),
    )
