from unittest.mock import AsyncMock

from aiogram import Bot
from aiogram.types import Update

from app.bot import middlewares
from app.bot.router import dispatcher


async def test_dialog(service, monkeypatch):
    clock = iter(range(100, 200))
    monkeypatch.setattr(middlewares, "monotonic", lambda: next(clock))
    dp = dispatcher()
    async with Bot("123:test") as bot:
        send = AsyncMock(return_value=True)
        monkeypatch.setattr(bot.session, "make_request", send)
        user = {"id": 7, "first_name": "Test", "is_bot": False}

        async def feed(text, *, button=False):
            message = {
                "chat": {"type": "private", "id": 7},
                "from": user,
                "date": 123,
                "message_id": 1,
                "text": text,
            }
            payload = (
                {"message": message}
                if not button and (":" not in text or text[0].isdigit())
                else {
                    "callback_query": {
                        "from": user,
                        "id": "x",
                        "chat_instance": "y",
                        "message": message,
                        "data": text,
                    }
                }
            )
            await dp.feed_update(
                bot,
                Update(update_id=1, **payload),
                service=service,
                zone="UTC",
            )
            return send.call_args.args[1].text

        assert "Genshin" in await feed("/start")
        assert "Select a language" in await feed("language", button=True)
        assert "Выберите сервер" in await feed("language:ru")
        assert (
            "Мои профили"
            in send.call_args.args[1].reply_markup.inline_keyboard[0][0].text
        )
        assert "Напоминания выключены" in await feed("notify", button=True)
        assert "UID пока" in await feed("uid:genshin")
        assert "Введите" in await feed("uid:genshin:edit")
        assert "Введите" in await feed("bad")
        assert "700123456" in await feed("700123456")
        assert "700123456" in await feed("start", button=True)
        assert "700123456" in await feed("language:en")
        assert "Forget" in await feed("uid:genshin:forget")
        assert "No UID saved" in await feed("uid:genshin:confirm")
        assert "IANA" in await feed("customzone", button=True)
        assert "Asia/Tokyo" in await feed("Asia/Tokyo")
        assert "Reminders are off" in await feed("/notify")
        assert "03:30" in await feed("notify:30")
        assert "Choose a server" in await feed("/server")
        assert "UTC+8" in await feed("server:Asia")
        assert "Asia/Tokyo" in await feed("timezone:Asia/Tokyo")
        assert "UTC-5" in await feed("server:America")
        assert "Enter the time" in await feed("notify:custom")
        assert "Choose a different time" in await feed("04:00")
        assert "03:25" in await feed("03:25")
        assert "Reminders are off" in await feed("notify:off")
        assert "Choose a game" in await feed("/add")
        assert "profile URL" in await feed("add:genshin")
        assert "Subscription saved" in await feed("123")
        assert "Choose a profile" in await feed("/list")
        assert "Active days" in await feed("check:1")
        assert "🟡" in await feed("history:1:30")
        assert "Choose which games" in await feed("games:genshin:off")
        assert "Genshin Impact" not in await feed("/start")
        assert "Choose a game" in await feed("/add")
        assert [
            row[0].callback_data
            for row in send.call_args.args[1].reply_markup.inline_keyboard
        ] == ["add:hsr", "add:zzz", "start"]
        assert "Honkai: Star Rail" in await feed("add:hsr")
        assert "Honkai: Star Rail" in await feed("123")
        assert "Zenless Zone Zero" in await feed("/add zzz 123")
        assert "Subscription not found" in await feed("check:1")
        assert "Choose which games" in await feed("games:genshin:on")
        assert "Subscription removed" in await feed("confirm:2")
        assert "Subscription removed" in await feed("confirm:3")
        assert "Remove subscription" in await feed("/remove 1")
        assert "Subscription removed" in await feed("confirm:1")
        service.collector.settings.allowed_telegram_ids = frozenset({8})
        assert "Access restricted" in await feed("/add 123")
        assert "Access restricted" in await feed("notify:30")
        assert "7" in await feed("/id")
        assert not await service.list(7)
        service.collector.settings.allowed_telegram_ids = frozenset({7})
        assert "Subscription saved" in await feed("/add 123")
