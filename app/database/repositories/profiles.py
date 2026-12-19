from sqlalchemy import select

from app.database.models import Profile, Subscription, User


async def find(session, info):
    return await session.scalar(
        select(Profile).filter_by(game=info.game, hoyolab_id=info.hoyolab_id)
    )


def subscribed():
    return select(Profile).where(
        select(Subscription.id).where(Subscription.profile_id == Profile.id).exists()
    )


async def ids(session, allowed=None):
    query = select(Subscription.profile_id).distinct()
    if allowed is not None:
        query = query.join(User).where(User.telegram_id.in_(allowed))
    return (await session.scalars(query)).all()


async def active(session, pid):
    return await session.scalar(subscribed().where(Profile.id == pid))
