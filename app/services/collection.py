import asyncio
from datetime import UTC, timedelta
from time import monotonic
from weakref import WeakValueDictionary

import httpx

from app.core.batch import current_batch
from app.core.enums import Status
from app.core.exceptions import SourceError
from app.core.game_clock import game_day
from app.core.schemas import ProfileInfo
from app.database.models import CheckLog, Snapshot, now
from app.database.repositories import profiles
from app.providers.base import GameStatsProvider


class Collector:
    def __init__(self, sessions, provider: GameStatsProvider, settings):
        self.sessions = sessions
        self.provider = provider
        self.settings = settings
        self.slots = asyncio.Semaphore(settings.max_concurrent_requests)
        self.locks = WeakValueDictionary()
        self.pause_until = None
        self.jobs = set()

    def lock(self, pid):
        return self.locks.setdefault(pid, asyncio.Lock())

    async def collect(self, pid, force=False):
        async with self.lock(pid), self.slots:
            async with self.sessions() as session:
                p = await profiles.active(session, pid)
                if p and p.failures and getattr(self.provider, "enabled", False):
                    reason = await profiles.last_error(session, pid)
                    if reason in {
                        "auth_disabled",
                        "login_required",
                        "verification_required",
                        "401",
                        "403",
                    }:
                        p.next_attempt = None
                        p.last_checked_at = None
            stamp = now()
            if not p or (self.pause_until and stamp < self.pause_until):
                return
            if p.next_attempt and stamp < p.next_attempt:
                return
            if (
                not force
                and p.last_checked_at
                and stamp - p.last_checked_at
                < timedelta(seconds=self.settings.cache_ttl_seconds)
            ):
                return
            info = ProfileInfo(
                game=p.game,
                hoyolab_id=p.hoyolab_id,
                server=p.server,
                game_uid=p.game_uid,
                nickname=p.nickname,
            )
            start = monotonic()
            failure = None
            snapshot = None
            try:
                async with asyncio.timeout(self.settings.request_timeout_seconds):
                    data = await self.provider.fetch_stats(info)
                if (
                    data.game != p.game
                    or data.hoyolab_id not in (p.hoyolab_id, None)
                    or (p.game_uid and data.game_uid and data.game_uid != p.game_uid)
                    or (p.server and data.server and data.server != p.server)
                    or type(data.active_days) is not int
                    or not 0 <= data.active_days < 2**63
                    or not data.source
                ):
                    raise SourceError(Status.DATA_INCONSISTENT, "invalid_data")
                server = data.server or p.server
                try:
                    day = game_day(p.game, server, data.fetched_at)
                except KeyError:
                    raise SourceError(code="unknown_server") from None
                at = data.fetched_at
                if at.tzinfo:
                    at = at.astimezone(UTC).replace(tzinfo=None)
                batch = current_batch.get()
                if (
                    at < (batch.started if batch else stamp)
                    or at > now()
                    or (p.last_successful_check_at and at <= p.last_successful_check_at)
                ):
                    raise SourceError(Status.STALE_DATA, "timestamp")
                snapshot = Snapshot(
                    profile_id=pid,
                    active_days=data.active_days,
                    collected_at=at,
                    game_day=day,
                    source=data.source,
                )
            except SourceError as exc:
                failure = exc
            except (TimeoutError, httpx.HTTPError):
                failure = SourceError(code="network")
            checked = now()
            async with self.sessions.begin() as s:
                p = await profiles.active(s, pid)
                if not p:
                    return
                if failure:
                    p.failures += 1
                    delay = max(
                        failure.retry_after,
                        min(86400, 60 * 2 ** min(11, p.failures - 1)),
                    )
                    if failure.status in (
                        Status.PROFILE_PRIVATE,
                        Status.PROFILE_NOT_FOUND,
                    ):
                        delay = max(delay, 86400)
                    p.next_attempt = checked + timedelta(seconds=delay)
                    if failure.code in {
                        "auth_disabled",
                        "login_required",
                        "verification_required",
                        "401",
                        "403",
                    }:
                        p.next_attempt = None
                    if failure.retry_after or failure.code == "429":
                        self.pause_until = p.next_attempt
                    p.availability_status = failure.status
                else:
                    p.next_attempt = None
                    p.failures = 0
                    p.nickname = data.nickname or p.nickname
                    p.game_uid = data.game_uid or p.game_uid
                    p.server = server
                    p.last_successful_check_at = at
                    p.availability_status = "OK"
                    s.add(snapshot)
                p.last_checked_at = checked
                s.add(
                    CheckLog(
                        profile_id=pid,
                        checked_at=checked,
                        status=p.availability_status,
                        error_code=failure.code if failure else None,
                        duration_ms=int(1000 * (monotonic() - start)),
                    )
                )
