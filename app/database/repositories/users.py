from sqlalchemy import select

from app.database.models import User


async def ensure(session, telegram_id):
    user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
    if not user:
        user = User(telegram_id=telegram_id)
        session.add(user)
        await session.flush()
    return user
