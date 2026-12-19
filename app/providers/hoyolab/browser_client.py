"""Guest diagnostics. Never print headers, response bodies or query strings."""

import re
from urllib.parse import urlsplit

from playwright.async_api import Error, async_playwright


async def inspect_guest(uid):

    if not re.fullmatch("[1-9][0-9]{0,18}", uid):
        raise SystemExit("A HoYoLAB ID is required.")
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        for url in [
            f"https://www.hoyolab.com/accountCenter/postList?id={uid}",
            "https://act.hoyolab.com/app/community-game-records-sea/index.html",
        ]:
            ctx = await browser.new_context(service_workers="block", locale="en-US")

            async def guard(route):
                u = urlsplit(route.request.url)
                if u.scheme == "https" and any(
                    u.hostname == d or u.hostname.endswith("." + d)
                    for d in (
                        "hoyolab.com",
                        "hoyoverse.com",
                    )
                ):
                    await route.continue_()
                else:
                    await route.abort()

            await ctx.route("**/*", guard)
            page = await ctx.new_page()
            responses = []
            page.on("response", lambda r, items=responses: items.append(r))
            try:
                await page.goto(url, wait_until="domcontentloaded")
                await page.wait_for_timeout(6500)
                for r in responses:
                    if r.request.resource_type not in ("document", "xhr", "fetch"):
                        continue
                    u = urlsplit(r.url)
                    try:
                        body = await r.body()
                    except Error:
                        continue
                    code = re.search(rb'"retcode"\s*:\s*(-?\d+)', body)
                    if (
                        u.hostname == "bbs-api-os.hoyolab.com"
                        and u.path == "/game_record/card/wapi/getGameRecordCard"
                    ):
                        from urllib.parse import parse_qs

                        print(
                            "card",
                            r.request.method,
                            list(parse_qs(u.query)),
                            parse_qs(u.query) == {"uid": [uid]},
                        )
                    print(
                        r.status,
                        u.hostname,
                        u.path[:110],
                        len(body),
                        code[1] if code else "-",
                        b"active_day_number" in body,
                    )
                body = await page.locator("body").inner_text(timeout=3000)
                print(
                    "DOM",
                    len(body),
                    re.findall(
                        "days active|active days|log in|sign in|battle chronicle|captcha",
                        body,
                        re.IGNORECASE,
                    )[:10],
                )
            except Error:
                print("Browser error")
            finally:
                await ctx.close()
        await browser.close()
