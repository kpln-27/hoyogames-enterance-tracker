import json
import re
from datetime import UTC, datetime

from app.core.enums import Status
from app.core.exceptions import SourceError
from app.core.games import CARD_IDS, REGIONS
from app.core.schemas import GameStats


def decode(body):
    try:
        data = json.loads(body)
    except (ValueError, RecursionError):
        data = None
    if not isinstance(data, dict) or type(data.get("retcode")) is not int:
        raise SourceError(code="unverified_schema")
    code = data["retcode"]
    if code in (-100, 10001):
        raise SourceError(code="login_required")
    if code in (10041, 1034, 10035, 5003):
        raise SourceError(code="verification_required")
    if code == 10102:
        raise SourceError(Status.PROFILE_PRIVATE, "private")
    if code in (10101, -110, 429):
        raise SourceError(code="429", retry_after=86400 if code == 10101 else 300)
    if code != 0:
        raise SourceError(code="unexpected_response")
    return data.get("data")


def diagnose(body: bytes):
    decode(body)
    raise SourceError(code="unverified_schema")


def parse_card(body, profile, fetched_at=None):
    """Match the public game card schema documented in genshin.py 1.7.32."""
    data = decode(body)
    if not isinstance(data, dict) or not isinstance(data.get("list"), list):
        raise SourceError(code="unverified_schema")
    cards = [
        c
        for c in data["list"]
        if isinstance(c, dict) and c.get("game_id") == CARD_IDS[profile.game]
    ]
    if not cards:
        raise SourceError(code="no_visible_card")
    if len(cards) != 1:
        raise SourceError(code="ambiguous_card")
    card = cards[0]
    if card.get("is_public") is False:
        raise SourceError(Status.PROFILE_PRIVATE, "private")
    if card.get("is_public") is not True or card.get("has_role") is not True:
        raise SourceError(code="no_visible_card")
    region = card.get("region")
    uid = str(card.get("game_role_id"))
    entries = card.get("data")
    if (
        not isinstance(region, str)
        or region not in REGIONS[profile.game]
        or not re.fullmatch("[1-9][0-9]{8,9}", uid)
        or not isinstance(entries, list)
    ):
        raise SourceError(code="unverified_schema")
    # Avoid trusting the position alone if HoYoLAB changes the order of metrics.
    days = [
        entry.get("value")
        for entry in entries
        if isinstance(entry, dict)
        and str(entry.get("name", "")).strip().casefold()
        in {"days active", "active days"}
    ]
    if len(days) != 1 or not re.fullmatch("[0-9]{1,6}", str(days[0])):
        raise SourceError(code="unverified_counter")
    name = card.get("nickname")
    return GameStats(
        game=profile.game,
        hoyolab_id=profile.hoyolab_id,
        server=REGIONS[profile.game][region],
        nickname=name[:100] if isinstance(name, str) and name else None,
        game_uid=uid,
        active_days=int(days[0]),
        fetched_at=fetched_at or datetime.now(UTC),
        source="hoyolab.record_card",
    )
