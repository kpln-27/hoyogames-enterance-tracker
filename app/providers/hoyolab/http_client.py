"""Explicit diagnostic only. No cookie persistence or redirect following."""

from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx

from app.core.exceptions import SourceError

from .validators import profile_id

CARD = "https://bbs-api-os.hoyolab.com/game_record/card/wapi/getGameRecordCard"


def retry_seconds(value):
    if not value:
        return 0
    try:
        if value.isascii() and value.isdigit():
            return min(int(value), 10**10)
        return max(
            0, (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds()
        )
    except (ValueError, TypeError, OverflowError):
        return 0


async def card(uid, timeout=30, transport=None):
    try:
        async with httpx.AsyncClient(
            trust_env=False,
            follow_redirects=False,
            timeout=timeout,
            transport=transport,
        ) as client:
            response = await client.get(CARD, params={"uid": profile_id(uid)})
            if response.status_code != 200:
                raise SourceError(
                    code=str(response.status_code),
                    retry_after=retry_seconds(response.headers.get("Retry-After")),
                )
            return response.content
    except httpx.HTTPError as e:
        raise SourceError(code="network") from e
