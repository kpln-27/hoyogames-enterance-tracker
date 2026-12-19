from typing import Protocol

from app.core.schemas import GameStats, ProfileInfo


class GameStatsProvider(Protocol):
    async def resolve_profile(
        self, reference: str, *, game: str = "Genshin Impact"
    ) -> ProfileInfo: ...
    async def fetch_stats(self, profile: ProfileInfo) -> GameStats: ...
