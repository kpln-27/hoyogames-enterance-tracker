import asyncio
import json
from datetime import datetime

import httpx
import pytest
from sqlalchemy import select

from app.core.enums import Status
from app.core.exceptions import InputError, SourceError
from app.core.game_clock import game_day
from app.core.games import GAMES
from app.database.models import CheckLog, Snapshot
from app.providers.hoyolab.auth import session_secret
from app.providers.hoyolab.http_client import CARD
from app.providers.hoyolab.provider import HoyolabProvider
from app.scheduler.jobs import sweep
from app.scheduler.manager import schedule, shutdown
from app.services.preferences import save_uid, uid_for


def response():
    return {
        "retcode": 0,
        "data": {
            "list": [
                {
                    "game_id": code,
                    "has_role": True,
                    "is_public": True,
                    "game_role_id": uid,
                    "nickname": "Test",
                    "region": region,
                    "data": [{"name": "Days Active", "value": str(code + 40)}],
                }
                for code, region, uid in [
                    (2, "os_euro", "700000001"),
                    (6, "prod_official_usa", "600000001"),
                    (8, "prod_gf_jp", "130000001"),
                ]
            ]
        },
    }


def provider(handler):
    return HoyolabProvider(
        session_secret(json.dumps({"ltuid_v2": "12", "ltoken_v2": "mock"})),
        transport=httpx.MockTransport(handler),
    )


async def test_game_batch(service):
    requests = []

    def handler(req):
        requests.append(req)
        assert req.headers["cookie"] == "ltuid_v2=12; ltoken_v2=mock"
        assert str(req.url) == CARD + "?uid=123"
        return httpx.Response(200, json=response())

    c = service.collector
    c.provider = provider(handler)
    c.settings.hoyolab_auth_enabled = True
    for key in GAMES:
        p, _, _ = await service.add(1, "123", key)
        await service.report(1, p.id, 30)
    await service.add(2, "123", "zzz")
    scheduler = schedule(c)
    try:
        assert not scheduler.get_jobs()
        assert not requests
        await sweep(c)
        assert len(requests) == 1
        async with service.sessions() as s:
            snapshots = (await s.scalars(select(Snapshot))).all()
            assert sorted(x.active_days for x in snapshots) == [42, 46, 48]
            assert len({x.collected_at for x in snapshots}) == 1
        assert {p.server for p in await service.list(1)} == {
            "Europe",
            "America",
            "Asia",
        }
        await service.report(1, 1, refresh=True)
        assert len(requests) == 1
    finally:
        await shutdown(scheduler, c)


async def test_hide_and_restore(service):
    a, _, _ = await service.add(1, "123", "hsr")
    await service.add(2, "123", "hsr")
    await service.show_game(1, "hsr", False)
    with pytest.raises(InputError):
        await service.report(1, a.id, refresh=True)
    with pytest.raises(InputError):
        await service.add(1, "456", "hsr")
    assert await service.list(1) == []
    await service.show_game(2, "hsr", False)
    await sweep(service.collector)
    assert service.collector.provider.calls == 0
    await service.show_game(1, "hsr", True)
    await sweep(service.collector)
    assert service.collector.provider.calls == 1
    assert (await service.list(1))[0].id == a.id
    assert not await service.list(2)


async def test_manual_only(service):
    collector = service.collector
    await service.add(1, "123", "zzz")
    collector.settings.hoyolab_auth_enabled = True
    scheduler = schedule(collector)
    try:
        await asyncio.sleep(0.05)
        assert not scheduler.get_jobs()
        assert collector.provider.calls == 0
        async with service.sessions() as s:
            assert await s.scalar(select(CheckLog)) is None
        await service.report(1, 1, refresh=True)
        assert collector.provider.calls == 1
    finally:
        await shutdown(scheduler, collector)


async def test_uid_per_game(service):
    for i, key in enumerate(GAMES):
        await save_uid(service.sessions, 1, str(100000000 + i), key)
    for i, key in enumerate(GAMES):
        assert await uid_for(service.sessions, 1, key) == str(100000000 + i)
    await save_uid(service.sessions, 1, None, "hsr")
    assert await uid_for(service.sessions, 1, "zzz") == "100000002"


@pytest.mark.parametrize("game", GAMES.values())
@pytest.mark.parametrize(
    ("server", "hour"),
    [("Europe", 3), ("Asia", 20), ("America", 9), ("TW, HK, MO", 20)],
)
def test_clock(game, server, hour):
    before = game_day(game, server, datetime(2026, 1, 2, hour - 1, 59))
    after = game_day(game, server, datetime(2026, 1, 2, hour))
    assert (after - before).days == 1


@pytest.mark.parametrize("code", [10001, -100, 1034, 10041, 10101, -110])
async def test_single_denial(code):
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(200, json={"retcode": code})

    client = provider(handler)
    for tid in ("123", "456"):
        with pytest.raises(SourceError):
            await client.fetch_stats(await client.resolve_profile(tid))
    assert len(calls) == 1


async def test_private_card(service):
    data = response()
    data["data"]["list"][1]["is_public"] = False
    service.collector.provider = provider(lambda _: httpx.Response(200, json=data))
    await service.add(1, "123", "hsr")
    _, last, days = await service.report(1, 1, refresh=True)
    assert not last and days[0][1].status == Status.PROFILE_PRIVATE


async def test_no_guessing_from_position():
    data = response()
    data["data"]["list"][2]["data"][0]["name"] = "Agents"
    client = provider(lambda _: httpx.Response(200, json=data))
    with pytest.raises(SourceError) as err:
        await client.fetch_stats(await client.resolve_profile("123", game=GAMES["zzz"]))
    assert err.value.code == "unverified_counter"


async def test_no_redirect():
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(302, headers={"Location": "https://example.org"})

    client = provider(handler)
    with pytest.raises(SourceError):
        await client.fetch_stats(await client.resolve_profile("123"))
    assert len(calls) == 1 and not client.enabled
