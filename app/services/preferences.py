import re

from app.core.exceptions import InputError
from app.database.repositories import preferences


async def language_for(sessions, tid):
    item = await preferences.read(sessions, tid)
    return (item.language if item else None) or "en"


async def change_language(sessions, tid, language):
    if language not in ("en", "ru"):
        raise InputError("Choose English or Russian.")
    await preferences.save(sessions, tid, language=language)


async def uid_for(sessions, tid, key="genshin"):
    return (await preferences.personal_uids(sessions, tid)).get(key)


async def saved_uids(sessions, tid):
    return await preferences.personal_uids(sessions, tid)


async def save_uid(sessions, tid, uid, key="genshin"):
    if uid is not None and not re.fullmatch("[1-9][0-9]{8,9}", uid):
        raise InputError("Enter a 9 or 10 digit game UID.")
    await preferences.store_uid(sessions, tid, key, uid)
