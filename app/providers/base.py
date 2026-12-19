from typing import Protocol

from app.core.schemas import GameStats, ProfileInfo


class GameStatsProvider(Protocol):
    async def resolve_profile(self, reference: str) -> ProfileInfo: ...
    async def fetch_stats(self, profile: ProfileInfo) -> GameStats: ...
