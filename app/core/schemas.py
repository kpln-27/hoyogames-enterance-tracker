from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, kw_only=True)
class ProfileInfo:
    game: str
    hoyolab_id: str | None = None
    game_uid: str | None = None
    nickname: str | None = None
    server: str | None = None


@dataclass(frozen=True, kw_only=True)
class GameStats(ProfileInfo):
    active_days: int
    fetched_at: datetime
    source: str
