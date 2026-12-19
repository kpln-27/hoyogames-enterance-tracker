from sqlalchemy import delete, select
from sqlalchemy.dialects.sqlite import insert

from app.database.models import SavedUID, ServerPreference


async def personal_uids(sessions, tid):
    async with sessions() as session:
        return dict(
            (
                await session.execute(
                    select(SavedUID.game, SavedUID.uid).where(
                        SavedUID.telegram_id == tid
                    )
                )
            ).all()
        )


async def store_uid(sessions, tid, key, value):
    async with sessions.begin() as s:
        if value is None:
            await s.execute(delete(SavedUID).filter_by(telegram_id=tid, game=key))
        else:
            stmt = insert(SavedUID).values(telegram_id=tid, game=key, uid=value)
            await s.execute(
                stmt.on_conflict_do_update(
                    index_elements=["telegram_id", "game"], set_={"uid": value}
                )
            )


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
