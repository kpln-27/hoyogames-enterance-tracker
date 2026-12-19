import asyncio
import logging
from datetime import UTC, datetime, timedelta

from pydantic import SecretStr

from app.core.batch import current_batch
from app.core.exceptions import SourceError
from app.core.schemas import GameStats, ProfileInfo

from .http_client import card
from .parser import parse_card
from .validators import profile_id


class HoyolabProvider:
    def __init__(self, session: SecretStr | None = None, transport=None):
        self._session = session
        self._transport = transport
        self._lock = asyncio.Lock()
        self.blocked = None
        self.resume_at = None

    @property
    def enabled(self):
        return self._session is not None and not self.blocked

    async def resolve_profile(
        self, reference: str, *, game: str = "Genshin Impact"
    ) -> ProfileInfo:
        return ProfileInfo(game=game, hoyolab_id=profile_id(reference))

    async def fetch_stats(self, profile: ProfileInfo) -> GameStats:
        async with self._lock:
            if not self.enabled:
                raise SourceError(code=self.blocked or "auth_disabled")
            if self.resume_at and datetime.now(UTC) < self.resume_at:
                raise SourceError(
                    code="429",
                    retry_after=(self.resume_at - datetime.now(UTC)).total_seconds(),
                )
            try:
                batch = current_batch.get()
                cached = batch.responses.get(profile.hoyolab_id) if batch else None
                if cached is None:
                    raw = await card(
                        profile.hoyolab_id,
                        transport=self._transport,
                        session=self._session,
                    )
                    cached = (raw, datetime.now(UTC))
                    if batch:
                        batch.responses[profile.hoyolab_id] = cached
                return parse_card(cached[0], profile, cached[1])
            except SourceError as exc:
                if exc.code in {
                    "login_required",
                    "verification_required",
                    "401",
                    "403",
                    "unverified_schema",
                    "unexpected_response",
                    "unverified_counter",
                } or exc.code.startswith("3"):
                    self.blocked = exc.code
                    logging.getLogger(__name__).warning(
                        "HoYoLAB checks suspended (%s). Review the provider and session before restarting.",
                        exc.code,
                    )
                if exc.code == "429" or exc.retry_after:
                    self.resume_at = datetime.now(UTC) + timedelta(
                        seconds=max(60, exc.retry_after)
                    )
                raise
