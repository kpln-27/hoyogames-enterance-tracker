from app.bot import keyboards as kb
from app.bot import messages as msg
from app.core.exceptions import InputError


async def history(message, tid, service, pid, period):
    if period not in ("7", "30"):
        raise InputError("Choose 7 or 30 days.")
    await message.answer(
        msg.history(await service.report(tid, pid, int(period))),
        reply_markup=kb.actions(pid),
    )
