from sqlalchemy import delete, select, update
from sqlalchemy.dialects.sqlite import insert

from app.database.models import Reminder, ServerPreference


async def zone_for(sessions, tid, default):
    async with sessions() as s:
        return (
            await s.scalar(
                select(ServerPreference.timezone).where(
                    ServerPreference.telegram_id == tid
                )
            )
            or default
        )


async def set_zone(sessions, tid, zone):
    async with sessions.begin() as s:
        stmt = insert(ServerPreference).values(
            telegram_id=tid, server="Europe", timezone=zone
        )
        await s.execute(
            stmt.on_conflict_do_update(
                index_elements=["telegram_id"], set_={"timezone": zone}
            )
        )


async def server_for(sessions, tid):
    async with sessions() as s:
        preference = await s.get(ServerPreference, tid)
        return preference.server if preference else "Europe"


async def set_server(s, tid, server):
    stmt = insert(ServerPreference).values(telegram_id=tid, server=server)
    await s.execute(
        stmt.on_conflict_do_update(
            index_elements=["telegram_id"], set_={"server": server}
        )
    )
    return await s.get(Reminder, tid)


async def configure(sessions, tid, minutes, due_at):
    async with sessions.begin() as s:
        if minutes is None:
            await s.execute(delete(Reminder).where(Reminder.telegram_id == tid))
            return
        values = {"minutes_before": minutes, "due_at": due_at}
        stmt = insert(Reminder).values(telegram_id=tid, **values)
        await s.execute(
            stmt.on_conflict_do_update(index_elements=["telegram_id"], set_=values)
        )


async def get(sessions, tid):
    async with sessions() as s:
        return await s.get(Reminder, tid)


async def pending(sessions, stamp):
    async with sessions() as s:
        return (
            await s.execute(
                select(
                    Reminder,
                    ServerPreference.server,
                    ServerPreference.timezone,
                    ServerPreference.language,
                )
                .outerjoin(
                    ServerPreference,
                    ServerPreference.telegram_id == Reminder.telegram_id,
                )
                .where(Reminder.due_at <= stamp)
                .order_by(Reminder.due_at)
            )
        ).all()


async def advance(sessions, item, next_due):
    async with sessions.begin() as s:
        result = await s.execute(
            update(Reminder)
            .where(
                Reminder.telegram_id == item.telegram_id,
                Reminder.due_at == item.due_at,
                Reminder.minutes_before == item.minutes_before,
            )
            .values(due_at=next_due)
        )
        return result.rowcount == 1
