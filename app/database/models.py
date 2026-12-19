from datetime import UTC, date, datetime

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now():
    return datetime.now(UTC).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Record:
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(default=now)


class User(Record, Base):
    __tablename__ = "users"
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True)


class SavedUID(Base):
    __tablename__ = "saved_uids"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game: Mapped[str] = mapped_column(primary_key=True)
    uid: Mapped[str]


class HiddenGame(Base):
    __tablename__ = "hidden_games"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    game: Mapped[str] = mapped_column(primary_key=True)


class ServerPreference(Base):
    __tablename__ = "server_preferences"
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    server: Mapped[str]
    timezone: Mapped[str | None]
    language: Mapped[str | None]


class Reminder(Base):
    __tablename__ = "reminders"
    __table_args__ = (CheckConstraint("minutes_before BETWEEN 1 AND 1439"),)
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    minutes_before: Mapped[int]
    due_at: Mapped[datetime] = mapped_column(index=True)


class Profile(Record, Base):
    __tablename__ = "profiles"
    __table_args__ = (
        UniqueConstraint("game", "hoyolab_id"),
        UniqueConstraint("game", "server", "game_uid"),
        {"sqlite_autoincrement": True},
    )
    hoyolab_id: Mapped[str]
    game_uid: Mapped[str | None]
    game: Mapped[str]
    server: Mapped[str | None]
    nickname: Mapped[str | None]
    profile_url: Mapped[str]
    last_checked_at: Mapped[datetime | None]
    last_successful_check_at: Mapped[datetime | None]
    availability_status: Mapped[str]
    next_attempt: Mapped[datetime | None]
    failures: Mapped[int] = mapped_column(default=0)


class Subscription(Record, Base):
    __tablename__ = "subscriptions"
    __table_args__ = (UniqueConstraint("user_id", "profile_id"),)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    profile_id: Mapped[int] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True
    )
    custom_name: Mapped[str | None]


class Snapshot(Base):
    __tablename__ = "snapshots"
    __table_args__ = (
        UniqueConstraint("profile_id", "collected_at"),
        CheckConstraint("active_days>=0"),
        Index("day_idx", "profile_id", "game_day"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE")
    )
    active_days: Mapped[int]
    collected_at: Mapped[datetime]
    game_day: Mapped[date]
    source: Mapped[str]


class CheckLog(Base):
    __tablename__ = "check_logs"
    __table_args__ = (Index("log_idx", "profile_id", "checked_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE")
    )
    checked_at: Mapped[datetime]
    status: Mapped[str]
    error_code: Mapped[str | None]
    duration_ms: Mapped[int]
