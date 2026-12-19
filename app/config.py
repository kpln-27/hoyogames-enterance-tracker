from pathlib import Path

from pydantic import PositiveInt, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.schedule import check_times


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    allowed_telegram_ids: frozenset[PositiveInt] | None = None

    def permits(self, tid: int) -> bool:
        return self.allowed_telegram_ids is None or tid in self.allowed_telegram_ids

    bot_token: SecretStr = SecretStr("")
    database_url: str = "sqlite+aiosqlite:///data/tracker.db"
    hoyolab_auth_enabled: bool = False
    hoyolab_session_file: Path | None = None
    stats_check_times_utc: str = ""
    stats_stale_minutes: PositiveInt = 60

    @field_validator("stats_check_times_utc")
    @classmethod
    def validate_times(cls, value):
        return ",".join(check_times(value))

    cache_ttl_seconds: PositiveInt = 300
    request_timeout_seconds: PositiveInt = 30
    max_concurrent_requests: PositiveInt = 2
    max_profiles_per_user: PositiveInt = 10
    display_timezone: str = "UTC"
    log_level: str = "INFO"
