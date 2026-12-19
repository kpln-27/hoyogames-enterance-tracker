# Architecture

## Data flow

1. Aiogram accepts messages and button callbacks in private chats. Guard limits the rate of requests and checks the user's Telegram ID against the access list. Anyone can use `/id` to see their own ID. The bot keeps conversation state in memory. Button callbacks carry an internal profile number. Before reading or removing a subscription, the service checks that it belongs to the sender. The bot escapes profile text before rendering HTML.
2. Profiles resolves a reference locally and creates a subscription per game and HoYoLAB ID. No network request occurs on registration. Hiding a game filters profile access and scheduled eligibility for that user.
3. Collector checks for subscribers, cached results, and the next allowed attempt. A per-profile lock prevents concurrent checks within one process. A semaphore limits overall concurrency. Network requests run outside the write transaction. A single transaction updates the profile, records the attempt, and saves a snapshot on success.
4. The repositories use asynchronous SQLAlchemy and SQLite with foreign keys enabled. Unique constraints cover Telegram IDs, game and HoYoLAB ID pairs, known game/server/UID combinations, user/profile subscriptions, and snapshot times per profile. Each game and HoYoLAB ID pair identifies a single character. Supporting multiple characters on the same account would require extending this key.
5. APScheduler only registers statistics jobs for explicit daily UTC times with authentication enabled. There is no startup sweep. The worker groups eligible profiles by account and shares a successful response within each group. Reminders run independently. Backoff and Retry-After limit future attempts without creating retry jobs. SQLite stores individual retry deadlines. The process-wide pause and authentication suspension last until expiry or restart.

## Reminders and display time

The reminder schedule is independent of profile checks. Each user can select a server and an IANA display time zone. Switching servers preserves the lead time and recalculates the next reminder. Changing the display time zone affects formatting only. The scheduler skips restricted users and reminders that are at least five minutes late or past the reset. The server selected for reminders does not establish a tracked profile's region.

## Provider behavior

The guest mode makes no production HoYoLAB requests. The [optional operator session](HOYOLAB_AUTH.md) is supplied to HTTPX only for the fixed HTTPS card endpoint. Redirects are disabled. The provider serializes access, discards unrecognized responses, and never saves cookies to SQLite. Browser diagnostics are separate and guest-only.

To connect a verified source, implement GameStatsProvider and pass it to Collector in app/main.py. Return the actual UTC retrieval time, verified identifiers, the counter value, and a stable source name. Independently establish the maximum publication delay and supply max_delay as a timedelta. To support another game, add server mappings and reset rules to game_clock and expose game and provider selection in the interface. Registration currently expects HoYoLAB references. The activity comparison algorithm is independent of the client.

## Interpreting observations

SQLite timestamps represent UTC without a stored offset. The game day is the date after applying the server offset and subtracting four hours. DISPLAY_TIMEZONE provides the default display zone.

History groups snapshots by game day and loads the last reading before the requested period for comparison. It skips days before the profile was added. Without a known server, the bot cannot build a calendar. A single observation is insufficient to determine activity.

* 🟢 Activity detected. The count increased by one between two observations. Even after subtracting the maximum publication delay, the earlier observation falls within the same game day. Detection time is the time of the second observation. Confirmation requires a verified delay bound.
* ⚪ No activity detected. The latest count matches the previous day's value. A login may still be missing from the statistics.
* 🟡 Insufficient data. The increase spans a reset, observations are missing, or there is no reliable baseline.
* 🔴 Unavailable, inconsistent, or stale data. Decreases, incompatible sources, and impossible jumps indicate inconsistent statistics. STATS_STALE_MINUTES controls current-day freshness. A temporary error leaves confirmed activity visible with a warning.

The model assumes a nondecreasing counter that increases by at most one per game day. Tests exercise this assumption with synthetic observations. Actual HoYoLAB counter behavior still requires verification through a public source.
