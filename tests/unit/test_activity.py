from datetime import datetime, timedelta

import pytest

from app.core.enums import Status as S
from app.core.game_clock import game_day
from app.database.models import Snapshot
from app.services.activity import evaluate

GAME = "Genshin Impact"
RESET = datetime(2026, 1, 2, 3)


def sample(minutes, value):
    at = RESET + timedelta(minutes=minutes)
    return Snapshot(
        active_days=value,
        collected_at=at,
        game_day=game_day(GAME, "Europe", at),
        source="test",
    )


@pytest.mark.parametrize(
    ("server", "hour"),
    [("Europe", 3), ("Asia", 20), ("America", 9), ("TW, HK, MO", 20)],
)
def test_reset(server, hour):
    at = RESET.replace(hour=hour)
    assert game_day(GAME, server, at) - game_day(
        GAME, server, at - timedelta(seconds=1)
    ) == timedelta(days=1)


@pytest.mark.parametrize(
    ("before", "values", "expected"),
    [
        (None, [(10, 5)], S.INSUFFICIENT_DATA),
        (-1, [(10, 5)], S.NO_ACTIVITY_DETECTED),
        (-1, [(10, 5), (30, 6)], S.ACTIVE_TODAY),
        (-1, [(1, 5), (30, 6)], S.INSUFFICIENT_DATA),
        (-1, [(30, 6)], S.INSUFFICIENT_DATA),
        (-4500, [(30, 8)], S.INSUFFICIENT_DATA),
        (-4500, [(30, 5)], S.INSUFFICIENT_DATA),
        (-1, [(30, 4)], S.DATA_INCONSISTENT),
        (-1, [(30, 7)], S.INSUFFICIENT_DATA),
        (-1, [(10, 5), (30, 7)], S.DATA_INCONSISTENT),
        (-1, [(30, 5), (35, 4), (40, 5)], S.DATA_INCONSISTENT),
    ],
)
def test_evaluate(before, values, expected):
    result = evaluate(
        sample(before, 5) if before else None,
        [sample(*v) for v in values],
        game=GAME,
        server="Europe",
        day=RESET.date(),
        until=RESET + timedelta(minutes=40),
        stale_after=timedelta(hours=1),
        max_delay=timedelta(minutes=5),
    )
    assert result.status == expected


def test_outage_and_stale():
    args = {
        "game": GAME,
        "server": "Europe",
        "day": RESET.date(),
        "until": RESET + timedelta(hours=2),
        "stale_after": timedelta(hours=1),
    }
    rows = [sample(10, 5), sample(20, 6)]
    assert evaluate(sample(-5, 5), rows, **args).status == S.STALE_DATA
    result = evaluate(
        sample(-5, 5),
        rows,
        error=S.SOURCE_UNAVAILABLE,
        max_delay=timedelta(minutes=5),
        **args,
    )
    assert result.status == S.ACTIVE_TODAY
    assert result.detected == rows[-1].collected_at
