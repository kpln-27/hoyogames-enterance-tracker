from html import escape

from app.bot import keyboards as kb
from app.bot import messages as msg


async def remove(message, tid, service, pid, confirmed):
    if confirmed:
        await service.remove(tid, pid)
        return await message.answer("Подписка удалена.", reply_markup=kb.menu)
    p = await service.get(tid, pid)
    await message.answer(
        f"Удалить подписку {escape(msg.title(p))}?",
        reply_markup=kb.buttons(("Да, удалить", f"confirm:{pid}"), ("Отмена", "start")),
    )
