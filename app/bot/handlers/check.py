from app.bot import keyboards as kb
from app.bot import messages as msg


async def check(message, tid, service, pid, zone):
    report = await service.report(tid, pid, refresh=True)
    await message.answer(msg.render(report, zone), reply_markup=kb.actions(pid))
