from sqlalchemy import delete, select
from sqlalchemy.dialects.sqlite import insert

from app.database.models import HiddenGame


async def hidden(sessions, tid):
    async with sessions() as s:
        return set(
            await s.scalars(
                select(HiddenGame.game).where(HiddenGame.telegram_id == tid)
            )
        )


async def set_visible(sessions, tid, game, visible):
    async with sessions.begin() as s:
        if visible:
            await s.execute(delete(HiddenGame).filter_by(telegram_id=tid, game=game))
        else:
            await s.execute(
                insert(HiddenGame)
                .values(telegram_id=tid, game=game)
                .on_conflict_do_nothing()
            )
