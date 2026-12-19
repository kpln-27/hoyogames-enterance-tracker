from html import escape

from app.bot import keyboards as kb
from app.bot import messages as msg
from app.core.i18n import tr


async def remove(message, tid, service, pid, confirmed):
    if confirmed:
        await service.remove(tid, pid)
        return await message.answer(tr("Subscription removed."), reply_markup=kb.menu())
    p = await service.get(tid, pid)
    await message.answer(
        tr("Remove subscription {profile}?", profile=escape(msg.title(p))),
        reply_markup=kb.buttons(("Yes, remove", f"confirm:{pid}"), ("Cancel", "start")),
    )
