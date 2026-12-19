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


async def uid_for(sessions, tid):
    item = await preferences.read(sessions, tid)
    return item.saved_uid if item else None


async def save_uid(sessions, tid, uid):
    if uid is not None and not re.fullmatch("[1-9][0-9]{8,9}", uid):
        raise InputError("Enter a 9 or 10 digit game UID.")
    await preferences.save(sessions, tid, saved_uid=uid)
