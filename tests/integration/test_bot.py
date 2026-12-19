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
        user = {"id": 7, "first_name": "Тест", "is_bot": False}

        async def feed(text):
            message = {
                "chat": {"type": "private", "id": 7},
                "from": user,
                "date": 123,
                "message_id": 1,
                "text": text,
            }
            payload = (
                {"message": message}
                if ":" not in text or text[0].isdigit()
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
                zone="Europe/Moscow",
            )
            return send.call_args.args[1].text

        assert "Genshin" in await feed("/start")
        assert "выключены" in await feed("/notify")
        assert "03:30" in await feed("notify:30")
        assert "сервер" in await feed("/server")
        assert "UTC+8" in await feed("server:Asia")
        assert "Asia/Tokyo" in await feed("timezone:Asia/Tokyo")
        assert "UTC-5" in await feed("server:America")
        assert "Введите" in await feed("notify:custom")
        assert "Выберите" in await feed("04:00")
        assert "03:25" in await feed("03:25")
        assert "выключены" in await feed("notify:off")
        assert "ссылку" in await feed("/add")
        assert "сохранена" in await feed("123")
        assert "Выберите" in await feed("/list")
        assert "Активных дней" in await feed("check:1")
        assert "🟡" in await feed("history:1:30")
        assert "Удалить" in await feed("/remove 1")
        assert "удалена" in await feed("confirm:1")
        service.collector.settings.allowed_telegram_ids = frozenset({8})
        assert "Доступ ограничен" in await feed("/add 123")
        assert "Доступ ограничен" in await feed("notify:30")
        assert "7" in await feed("/id")
        assert not await service.list(7)
        service.collector.settings.allowed_telegram_ids = frozenset({7})
        assert "сохранена" in await feed("/add 123")
