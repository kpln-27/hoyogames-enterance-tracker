from sqlalchemy import select

from app.database.models import CheckLog, Snapshot


async def readings(session, pid, start):
    query = select(Snapshot).where(Snapshot.profile_id == pid)
    before = await session.scalar(
        query.where(Snapshot.game_day < start)
        .order_by(Snapshot.collected_at.desc())
        .limit(1)
    )
    rows = (
        await session.scalars(
            query.where(Snapshot.game_day >= start).order_by(Snapshot.collected_at)
        )
    ).all()
    return before, rows


async def logs(session, pid, since):
    return (
        await session.scalars(
            select(CheckLog)
            .where(CheckLog.profile_id == pid, CheckLog.checked_at >= since)
            .order_by(CheckLog.checked_at, CheckLog.id)
        )
    ).all()
