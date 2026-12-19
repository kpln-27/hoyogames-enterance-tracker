import logging
from collections import OrderedDict
from time import monotonic

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery

from app.bot.keyboards import buttons
from app.core.exceptions import InputError
from app.core.i18n import language, tr
from app.services.preferences import language_for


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
        if t - self.recent.get(tid, (-10, "en"))[0] < 0.8:
            if callback:
                await event.answer(
                    "Попробуйте через секунду."
                    if self.recent[tid][1] == "ru"
                    else "Try again in a second."
                )
            return
        lang = await language_for(data["service"].sessions, tid)
        self.recent[tid] = (t, lang)
        self.recent.move_to_end(tid)
        if len(self.recent) > 10000:
            self.recent.popitem(last=False)
        token = language.set(lang)
        try:
            if not callback and message.text.split("@", 1)[0].strip() == "/id":
                return await message.answer(
                    tr("Your Telegram ID: <code>{tid}</code>", tid=tid)
                )
            if not data["service"].collector.settings.permits(tid):
                denied = tr(
                    "Access restricted. Give the administrator your Telegram ID: {tid}.",
                    tid=tid,
                )
                if callback:
                    return await event.answer(denied, show_alert=True)
                return await message.answer(denied)
            if callback:
                await event.answer()
            return await handler(event, data)
        except InputError as exc:
            await message.answer(
                tr(str(exc)), reply_markup=buttons(("Main menu", "start"))
            )
        except Exception as exc:  # noqa: BLE001 - isolate independent requests
            logging.getLogger(__name__).error("Command failed: %s", type(exc).__name__)
            await message.answer(tr("Could not complete the command. Try again later."))
        finally:
            language.reset(token)
