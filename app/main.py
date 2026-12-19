import asyncio
from zoneinfo import ZoneInfo

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties

from app.bot.router import dispatcher
from app.config import Settings
from app.database.engine import database
from app.logging import configure
from app.providers.hoyolab.auth import load_session
from app.providers.hoyolab.provider import HoyolabProvider
from app.scheduler.manager import schedule, shutdown
from app.services.collection import Collector
from app.services.profiles import Profiles


async def main():
    cfg = Settings()
    token = cfg.bot_token.get_secret_value()
    if not token:
        raise SystemExit("Set BOT_TOKEN in the environment or .env file.")
    configure(cfg.log_level, token)
    ZoneInfo(cfg.display_timezone)
    async with Bot(token, default=DefaultBotProperties(parse_mode="HTML")) as bot:
        engine, sessions = database(cfg.database_url)
        try:
            collector = Collector(sessions, HoyolabProvider(load_session(cfg)), cfg)
            dp = dispatcher()
            scheduler = schedule(collector, bot)
            try:
                await dp.start_polling(
                    bot,
                    service=Profiles(collector),
                    zone=cfg.display_timezone,
                    close_bot_session=False,
                    handle_as_tasks=False,
                    allowed_updates=["message", "callback_query"],
                )
            finally:
                await shutdown(scheduler, collector)
        finally:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
