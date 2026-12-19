from app.core.exceptions import SourceError
from app.core.schemas import GameStats, ProfileInfo

from .validators import profile_id


class HoyolabProvider:
    """Only resolve the reference locally. Existence remains unverified."""

    async def resolve_profile(self, reference: str) -> ProfileInfo:
        return ProfileInfo(game="Genshin Impact", hoyolab_id=profile_id(reference))

    async def fetch_stats(self, profile: ProfileInfo) -> GameStats:
        # Guest requests consistently returned 10001. Do not retry a login wall.
        raise SourceError(code="login_required")
