# HoYoLAB guest access investigation

## December 19, 2026

After installing the probe dependencies and Chromium, run `python scripts/probe_hoyolab.py 103047195` from the project root. The example ID comes from a [public HoYoLAB post](https://www.hoyolab.com/article/938012). The script examines HTML, XHR and fetch responses, and visible text in two separate temporary browser contexts without signing in. It restricts browser requests to selected domains and waits 6.5 seconds after DOMContentLoaded. The output includes response metadata, the application return code, and whether the response contains the string active_day_number.

* The [profile page](https://www.hoyolab.com/accountCenter/postList?id=103047195) returned HTTP 200 and 7,213 bytes of HTML without the counter. JavaScript loaded userPost and user/full data with retcode 0. The visible text contained neither Days Active nor Active Days.
* The network log showed a GET request to [getGameRecordCard](https://bbs-api-os.hoyolab.com/game_record/card/wapi/getGameRecordCard) with a single uid parameter equal to the HoYoLAB ID from the profile link. The browser received HTTP 200, 54 bytes, and retcode 10001. A separate GET using the Python standard library without cookies also returned 10001 and Please login. The final HTTPX probe reproduced the login_required result. The observed request did not require a game UID. Lookup by game UID remains unverified.
* [Battle Chronicle](https://act.hoyolab.com/app/community-game-records-sea/index.html) returned HTML without the field. The getUserFullInfo request returned -100. The browser loaded a login page and displayed Log In. The active_day_number match in the fastcdn mi18n resource was a translation key. The [third-party client documentation](https://github.com/seriaati/genshin.py/blob/master/docs/battle_chronicle.md) also describes a login requirement for accessing days_active.

The pages tested did not establish a way for guests to retrieve the count. This was a limited investigation. Code 10001 establishes neither the existence of the player nor their privacy settings. Publication delay, the time of the daily increment, and cache behavior could not be measured. The application stores a pending subscription and reports SOURCE_UNAVAILABLE without creating a snapshot. Background tasks avoid repeating the request that required authentication.

## Genshin Impact game days

[GameWith](https://gamewith.net/genshin-impact/article/show/24897) and the [regional server guide](https://genshin.mgame.gg/guides/servers) describe a daily reset at 04:00 in each server's fixed time zone. Both are secondary sources.

| Region | UTC offset | Reset in UTC |
|---|---|---|
| America | −5 | 09:00 |
| Europe | +1 | 03:00 |
| Asia | +8 | 20:00 the previous day |
| TW, HK, MO | +8 | 20:00 the previous day |

The server reset time alone does not establish when the statistics update.

## Additional game support

The international regions and 04:00 server reset are also used for Honkai: Star Rail ([time zones](https://honkai.gg/server-time-notification/), [daily reset](https://esports.gg/news/honkai-star-rail/what-time-does-the-honkai-star-rail-daily-reset-happen/)) and Zenless Zone Zero ([reset schedule](https://zzz.senpailife.com/schedule/), [regional identifiers](https://playaware.gg/guides/zzz-uid)). These are secondary sources. The implementation uses the same fixed offsets for the four supported regions across all three games.

The record card schema and region identifiers were checked against [genshin.py 1.7.32](https://pypi.org/project/genshin/1.7.32/). Its card model maps game IDs 2, 6 and 8 to Genshin Impact, Honkai: Star Rail and Zenless Zone Zero and reads the first metric as days active. The tracker additionally requires an explicit English active-day label and a public role. Successful authenticated responses, label variants and publication latency have not been verified live. The library was inspected only during development. Production uses a single HTTPX request to the observed card endpoint.
