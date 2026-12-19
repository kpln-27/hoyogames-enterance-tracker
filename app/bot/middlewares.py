import logging
from collections import OrderedDict
from time import monotonic

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery

from app.core.exceptions import InputError


class Guard(BaseMiddleware):
    def __init__(self):
        self.recent = OrderedDict()

    async def __call__(self, handler, event, data):
        callback = isinstance(event, CallbackQuery)
        message = event.message if callback else event
        if not message or not event.from_user or message.chat.type != "private":
            return
        tid = event.from_user.id
        t = monotonic()
        if t - self.recent.get(tid, -10) < 0.8:
            if callback:
                await event.answer("Попробуйте через секунду.")
            return
        self.recent[tid] = t
        self.recent.move_to_end(tid)
        if len(self.recent) > 10000:
            self.recent.popitem(last=False)
        try:
            if not callback and message.text.split("@", 1)[0].strip() == "/id":
                return await message.answer(f"Ваш Telegram ID — <code>{tid}</code>")
            if not data["service"].collector.settings.permits(tid):
                denied = f"Доступ ограничен. Передайте администратору свой Telegram ID — {tid}."
                if callback:
                    return await event.answer(denied, show_alert=True)
                return await message.answer(denied)
            if callback:
                await event.answer()
            return await handler(event, data)
        except InputError as exc:
            await message.answer(str(exc))
        except Exception as exc:  # noqa: BLE001 - isolate independent requests
            logging.getLogger(__name__).error(
                "Ошибка обработки команды %s", type(exc).__name__
            )
            await message.answer("Не удалось выполнить команду. Попробуйте позже.")
