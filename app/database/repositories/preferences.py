from sqlalchemy.dialects.sqlite import insert

from app.database.models import ServerPreference


async def read(sessions, tid):
    async with sessions() as session:
        return await session.get(ServerPreference, tid)


async def save(sessions, tid, **changes):
    async with sessions.begin() as s:
        stmt = insert(ServerPreference).values(
            telegram_id=tid, server="Europe", **changes
        )
        await s.execute(
            stmt.on_conflict_do_update(index_elements=["telegram_id"], set_=changes)
        )
