import pytest

from app.config import Settings
from app.core.schemas import GameStats
from app.database.engine import database
from app.database.models import Base, now
from app.providers.hoyolab.provider import HoyolabProvider
from app.services.collection import Collector
from app.services.profiles import Profiles


class Fake(HoyolabProvider):
    enabled = True
    calls = 0
    error = None

    async def fetch_stats(self, profile):
        self.calls += 1
        if self.error:
            raise self.error
        return GameStats(
            game=profile.game,
            hoyolab_id=profile.hoyolab_id,
            nickname="<Alice>",
            server="Europe",
            game_uid=profile.hoyolab_id,
            active_days=5,
            fetched_at=now(),
            source="test",
        )


@pytest.fixture
async def service(tmp_path):
    cfg = Settings(
        _env_file=None, database_url=f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
    )
    engine, sessions = database(cfg.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield Profiles(Collector(sessions, Fake(), cfg))
    finally:
        await engine.dispose()
