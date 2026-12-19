import asyncio

from aiogram import Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.types import User

from app import main as entry
from app.database.engine import database
from app.database.models import Base


async def test_polling(tmp_path, monkeypatch):
    url = f"sqlite+aiosqlite:///{tmp_path / 'poll.db'}"
    engine, _ = database(url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("BOT_TOKEN", "123:test")
    monkeypatch.setattr(entry, "configure", lambda *_: None)
    dp = Dispatcher()
    monkeypatch.setattr(entry, "dispatcher", lambda: dp)
    ready = asyncio.Event()
    methods = []

    async def request(self, bot, method, timeout=None):
        methods.append(method.__api_method__)
        if method.__api_method__ == "getMe":
            return User(id=123, is_bot=True, first_name="Тест", username="test_bot")
        ready.set()
        await asyncio.sleep(30)
        return []

    monkeypatch.setattr(AiohttpSession, "make_request", request)
    async with asyncio.timeout(5):
        task = asyncio.create_task(entry.main())
        await ready.wait()
        await dp.stop_polling()
        await task
    assert methods[:2] == ["getMe", "getUpdates"]
