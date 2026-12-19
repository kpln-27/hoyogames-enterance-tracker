from datetime import UTC, timedelta

from app.core.games import GAMES

SERVER_OFFSETS = {"Europe": 1, "America": -5, "Asia": 8, "TW, HK, MO": 8}
OFFSETS = {game: SERVER_OFFSETS for game in GAMES.values()}


def game_day(game, server, stamp):
    if stamp.tzinfo:
        stamp = stamp.astimezone(UTC).replace(tzinfo=None)
    return (stamp + timedelta(hours=OFFSETS[game][server] - 4)).date()
