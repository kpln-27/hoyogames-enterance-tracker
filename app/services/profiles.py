import asyncio
from collections import defaultdict
from datetime import timedelta

from app.core.enums import Status
from app.core.exceptions import InputError
from app.core.game_clock import game_day
from app.core.games import GAMES
from app.database.models import Profile, Subscription, now
from app.database.repositories import games, profiles, snapshots, subscriptions, users
from app.providers.hoyolab.validators import profile_url

from .activity import Result, evaluate


class Profiles:
    def __init__(self, collector):
        self.collector = collector
        self.sessions = collector.sessions
        self.write = asyncio.Lock()

    async def visible_games(self, tid):
        return set(GAMES.values()) - await games.hidden(self.sessions, tid)

    async def show_game(self, tid, key, visible):
        await games.set_visible(self.sessions, tid, GAMES[key], visible)

    async def list(self, tid):
        async with self.sessions() as s:
            items = await subscriptions.owned(s, tid)
        visible = await self.visible_games(tid)
        return [p for p in items if p.game in visible]

    async def get(self, tid, pid):
        for p in await self.list(tid):
            if p.id == pid:
                return p
        raise InputError("Subscription not found.")

    async def add(self, tid, ref, key="genshin"):
        if key not in GAMES:
            raise InputError("Choose a supported game.")
        info = await self.collector.provider.resolve_profile(ref, game=GAMES[key])
        if info.game not in await self.visible_games(tid):
            raise InputError("Enable this game in Games first.")
        async with self.write, self.sessions.begin() as s:
            items = await subscriptions.owned(s, tid)
            p = await profiles.find(s, info)
            if p not in items:
                if len(items) >= self.collector.settings.max_profiles_per_user:
                    raise InputError("You have reached the profile limit.")
                user = await users.ensure(s, tid)
                if not p:
                    p = Profile(
                        game=info.game,
                        hoyolab_id=info.hoyolab_id,
                        profile_url=profile_url(info.hoyolab_id),
                        nickname=info.nickname,
                        server=info.server,
                        game_uid=info.game_uid,
                        availability_status=Status.INSUFFICIENT_DATA,
                    )
                    s.add(p)
                    await s.flush()
                s.add(Subscription(user_id=user.id, profile_id=p.id))
            pid = p.id
        return await self.report(tid, pid)

    async def remove(self, tid, pid):
        async with self.write, self.collector.lock(pid), self.sessions.begin() as s:
            if not await subscriptions.unsubscribe(s, tid, pid):
                raise InputError("Subscription not found.")

    async def report(self, tid, pid, days=1, refresh=False):
        await self.get(tid, pid)
        if refresh:
            await self.collector.collect(pid)
        p = await self.get(tid, pid)
        if not p.server:
            return p, None, [(None, Result(Status(p.availability_status)))]
        stamp = now()
        today = game_day(p.game, p.server, stamp)
        first = today - timedelta(days=days - 1)
        async with self.sessions() as s:
            prior, rows = await snapshots.readings(s, pid, first)
            logs = await snapshots.logs(s, pid, stamp - timedelta(days=days + 1))
        grouped = defaultdict(list)
        for row in rows:
            grouped[row.game_day].append(row)
        errors = {}
        for log in logs:
            errors[game_day(p.game, p.server, log.checked_at)] = (
                None if log.status == "OK" else Status(log.status)
            )
        results = []
        for i in range(days):
            day = first + timedelta(days=i)
            if day < game_day(p.game, p.server, p.created_at):
                continue
            entries = grouped[day]
            result = evaluate(
                prior,
                entries,
                game=p.game,
                server=p.server,
                day=day,
                until=stamp
                if day == today or not entries
                else entries[-1].collected_at,
                stale_after=timedelta(
                    minutes=self.collector.settings.stats_stale_minutes
                ),
                max_delay=getattr(self.collector.provider, "max_delay", None),
                error=errors.get(day)
                or (
                    Status(p.availability_status)
                    if day == today and p.availability_status != "OK" and not entries
                    else None
                ),
            )
            results.append((day, result))
            if entries:
                prior = entries[-1]
        return p, prior, results
