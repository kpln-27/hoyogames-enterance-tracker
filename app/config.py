from pydantic import PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    allowed_telegram_ids: frozenset[PositiveInt] | None = None

    def permits(self, tid: int) -> bool:
        return self.allowed_telegram_ids is None or tid in self.allowed_telegram_ids

    bot_token: SecretStr = SecretStr("")
    database_url: str = "sqlite+aiosqlite:///data/tracker.db"
    check_interval_minutes: PositiveInt = 30
    cache_ttl_seconds: PositiveInt = 300
    request_timeout_seconds: PositiveInt = 30
    max_concurrent_requests: PositiveInt = 2
    max_profiles_per_user: PositiveInt = 10
    display_timezone: str = "Europe/Moscow"
    log_level: str = "INFO"
