from sqlalchemy import select

from app.database.models import CheckLog, HiddenGame, Profile, Subscription, User


async def find(session, info):
    return await session.scalar(
        select(Profile).filter_by(game=info.game, hoyolab_id=info.hoyolab_id)
    )


async def last_error(session, pid):
    return await session.scalar(
        select(CheckLog.error_code)
        .where(CheckLog.profile_id == pid)
        .order_by(CheckLog.id.desc())
        .limit(1)
    )


def subscribed():
    return select(Profile).where(
        select(Subscription.id).where(Subscription.profile_id == Profile.id).exists()
    )


async def groups(session, allowed=None):
    query = (
        select(Subscription.profile_id, Profile.hoyolab_id)
        .join(User)
        .join(Profile, Subscription.profile_id == Profile.id)
        .where(
            ~select(HiddenGame.telegram_id)
            .where(
                HiddenGame.telegram_id == User.telegram_id,
                HiddenGame.game == Profile.game,
            )
            .exists()
        )
        .distinct()
    )
    if allowed is not None:
        query = query.where(User.telegram_id.in_(allowed))
    by_account = {}
    for pid, account in await session.execute(query):
        by_account.setdefault(account, []).append(pid)
    return list(by_account.values())


async def active(session, pid):
    return await session.scalar(subscribed().where(Profile.id == pid))
