from sqlalchemy import delete, select

from app.database.models import Profile, Subscription, User


async def owned(session, telegram_id):
    return (
        await session.scalars(
            select(Profile)
            .join(Subscription)
            .join(User)
            .where(User.telegram_id == telegram_id)
            .order_by(Profile.id)
        )
    ).all()


async def unsubscribe(session, telegram_id, pid):
    result = await session.execute(
        delete(Subscription).where(
            Subscription.profile_id == pid,
            Subscription.user_id.in_(
                select(User.id).filter_by(telegram_id=telegram_id)
            ),
        )
    )
    if result.rowcount:
        await session.execute(
            delete(Profile).where(
                Profile.id == pid,
                ~select(Subscription.id).where(Subscription.profile_id == pid).exists(),
            )
        )
        await session.execute(
            delete(User).where(
                User.telegram_id == telegram_id,
                ~select(Subscription.id)
                .where(Subscription.user_id == User.id)
                .exists(),
            )
        )
    return bool(result.rowcount)
