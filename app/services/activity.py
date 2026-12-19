from dataclasses import dataclass
from datetime import datetime, timedelta

from app.core.enums import Status as S
from app.core.game_clock import game_day


@dataclass(frozen=True)
class Result:
    status: S
    delta: int | None = None
    detected: datetime | None = None


def evaluate(
    previous, rows, *, game, server, day, until, stale_after, max_delay=None, error=None
):
    """Ordered UTC snapshots. max_delay must be a verified upper bound."""
    if not rows:
        return Result(error or S.INSUFFICIENT_DATA)
    last = rows[-1]
    delta = last.active_days - previous.active_days if previous else None
    prior = previous
    detected = None
    for row in rows:
        if prior:
            step = row.active_days - prior.active_days
            if (
                step < 0
                or step > (row.game_day - prior.game_day).days + 1
                or row.source != prior.source
            ):
                return Result(S.DATA_INCONSISTENT, delta)
            if (
                step == 1
                and max_delay is not None
                and game_day(game, server, prior.collected_at - max_delay) == day
            ):
                detected = row.collected_at
        prior = row
    if last.active_days - rows[0].active_days > 1:
        return Result(S.DATA_INCONSISTENT, delta)
    if detected:
        return Result(S.ACTIVE_TODAY, delta, detected)
    if error:
        return Result(error, delta)
    if until - last.collected_at > stale_after:
        return Result(S.STALE_DATA, delta)
    if delta == 0 and previous.game_day == day - timedelta(days=1):
        return Result(S.NO_ACTIVITY_DETECTED, 0)
    return Result(S.INSUFFICIENT_DATA, delta)
