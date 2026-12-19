from app.bot import keyboards as kb
from app.bot import messages as msg
from app.core.i18n import tr


async def check(message, tid, service, pid, zone):
    report = await service.report(tid, pid, refresh=True)
    text = msg.render(report, zone)
    if getattr(service.collector.provider, "enabled", True) is False:
        text = (
            tr("HoYoLAB checks are disabled or suspended. Contact the administrator.")
            + "\n\n"
            + text
        )
    await message.answer(text, reply_markup=kb.actions(pid))
