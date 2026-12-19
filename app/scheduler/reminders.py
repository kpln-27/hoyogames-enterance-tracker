import asyncio
import logging
from datetime import timedelta

from aiogram.exceptions import (
    TelegramAPIError,
    TelegramForbiddenError,
    TelegramRetryAfter,
)

from app.database.models import now
from app.database.repositories import reminders
from app.services.reminders import LABELS, SERVERS, local, next_due


async def deliver(collector, bot):
    task = asyncio.current_task()
    collector.jobs.add(task)
    try:
        if (
            getattr(collector, "telegram_pause", None)
            and now() < collector.telegram_pause
        ):
            return
        for item, preference, timezone in await reminders.pending(
            collector.sessions, now()
        ):
            stamp = now()
            reset = item.due_at + timedelta(minutes=item.minutes_before)
            server = preference or "Europe"
            following = next_due(stamp, item.minutes_before, server)
            if (
                not collector.settings.permits(item.telegram_id)
                or stamp >= reset
                or stamp - item.due_at >= timedelta(minutes=5)
            ):
                await reminders.advance(collector.sessions, item, following)
                continue
            zone = timezone or collector.settings.display_timezone
            text = f"🔔 Genshin Impact · {LABELS[server]}\nИгровые сутки сменятся в 04:00 (UTC{SERVERS[server]:+d}) — {local(reset, zone)} ({zone})."
            try:
                await bot.send_message(item.telegram_id, text)
            except TelegramForbiddenError:
                await reminders.configure(
                    collector.sessions, item.telegram_id, None, None
                )
                continue
            except TelegramRetryAfter as exc:
                collector.telegram_pause = now() + timedelta(seconds=exc.retry_after)
                break
            except TelegramAPIError as exc:
                logging.getLogger(__name__).warning(
                    "Ошибка уведомления %s", type(exc).__name__
                )
                continue
            await reminders.advance(collector.sessions, item, following)
            await asyncio.sleep(0.05)
    finally:
        collector.jobs.discard(task)
