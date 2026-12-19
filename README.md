**[English](README.md)** | [Русский](README.ru.md)

# HoYoLAB Activity Tracker Bot

A Telegram bot for Genshin Impact profile subscriptions and daily reset reminders. It uses long polling and works in private chats.

**HoYoLAB access as of December 19, 2026.** The game record card returned `10001 / Please login` to a guest, and Battle Chronicle displayed a login form. You can manage subscriptions and receive reminders, but the bot cannot currently retrieve a player's active-day count or determine daily activity. `/add` saves an unverified reference. `/check` reports `SOURCE_UNAVAILABLE`. History stays empty until the bot can collect verified observations. The app uses no HoYoLAB credentials or simulated production data.

See the [research notes](docs/RESEARCH.md) for the findings and sources and the [architecture guide](docs/ARCHITECTURE.md) for how the bot interprets observations.

## Quick start on Ubuntu

Use Ubuntu 24.04 or later with systemd, sudo access, and an internet connection. Send `/newbot` to [@BotFather](https://t.me/BotFather) and follow the prompts to obtain a Telegram bot token. Stop any other instance using the same token.

Copy the project to the server, open the project directory in a terminal, and run

```bash
sudo bash install.sh
```

If you have the packaged archive, run this command from the directory containing it instead.

```bash
tar -xzf hoyolab-tracker.tar.gz && cd hoyolab-tracker && sudo bash install.sh
```

Enter your sudo password if prompted. When the installer asks for the Telegram API token, paste it and press Enter. The terminal hides your input. The installer sets up Python and dependencies, verifies the token through `getMe`, and configures a systemd service that starts at boot and restarts on failure. Migrations run before startup. This installation requires neither Docker nor a manually created `.env` file.

Send `/start` to your bot in Telegram. If it does not respond, check the service and its logs.

```bash
sudo systemctl status hoyolab-tracker
sudo journalctl -u hoyolab-tracker -n 50 --no-pager
```

| Task | Command |
|---|---|
| Restart | `sudo systemctl restart hoyolab-tracker` |
| Stop and disable startup at boot | `sudo systemctl disable --now hoyolab-tracker` |
| Enable startup at boot and start now | `sudo systemctl enable --now hoyolab-tracker` |
| Update the application | Run `sudo bash install.sh` from the updated project directory. Press Enter to keep the current token. |

The installer places the application in `/opt/hoyolab-tracker` and stores the token in `/etc/hoyolab-tracker.env` with permissions `0600`. Keep that file private. The systemd service uses its own database at `/var/lib/hoyolab-tracker/tracker.db`. It does not import existing local or Docker databases automatically.

To back up the systemd database, stop the service, copy the file, and restart the service.

```bash
sudo systemctl stop hoyolab-tracker
sudo install -m 600 /var/lib/hoyolab-tracker/tracker.db "/root/tracker-$(date +%Y%m%d-%H%M%S).db"
sudo systemctl start hoyolab-tracker
```

## Administration on Ubuntu

Open the administration menu from any directory on the server.

```bash
sudo hoyoctl
```

If your installation predates the menu, run `sudo bash install.sh` once from the updated directory. Press Enter to keep your token. Reinstalling enables startup at boot and starts the service.

| Option | Action |
|---|---|
| 1 / 2 / 3 | Start, stop, or restart the service |
| 4 / 5 | Enable or disable startup at boot |
| 6 | Enter a new token privately and verify it with Telegram |
| 7 | Restrict access by Telegram ID or open access to everyone |
| 8 | Show the last 30 log entries |
| 9 | Update from GitHub or an unpacked local release |
| 0 | Exit |

To keep the bot off after a reboot, select 2 and then 5. Changing the token or access settings restarts a running service. A stopped service stays stopped.

### Update

Run `sudo hoyoctl` and choose **9 — Update**. Choose 1 to download the main branch from GitHub or 2 to supply an absolute path to a local release directory. Verify the source and commit before typing `yes`. The installer runs as root. Back up the database first. The update preserves the token, access list and boot settings. Only a running service restarts. A stopped service applies migrations on its next start. Reopen the menu after updating.

### Restrict access to selected users

By default, anyone can use the bot in a private chat. Ask each user to send `/id` to the bot and share their numeric Telegram ID with you. Choose **7 → 1**, enter the full list of IDs separated by spaces or commas, and include your own ID. For example, enter `123456789, 987654321`. Type `yes` to confirm. Each update replaces the **entire list**. Choose **7 → 2** to reopen access to everyone.

Users outside the list can still retrieve their own ID. The bot keeps their subscriptions and reminder settings but suspends notifications. A profile remains eligible for background checks if at least one permitted user subscribes to it. Only administrators with root access to the server can use the management menu.

For manual or Docker installations, set `ALLOWED_TELEGRAM_IDS=[123456789,987654321]` in `.env`, then restart the app or recreate the container. An empty list `[]` restricts everyone to ID lookup. Remove the setting to allow all users.

## Daily reset reminders

Use `/server` to choose a game server. The default is Europe. Each server resets at **04:00 server time**. Changing regions preserves your reminder lead time and recalculates the next delivery. This choice applies only to reminders. A tracked profile's server must come from its game statistics.

| Server | Fixed offset | Reset in UTC |
|---|---|---|
| Europe | UTC+1 | 03:00 |
| Asia | UTC+8 | 20:00 the previous day |
| TW, HK, MO | UTC+8 | 20:00 the previous day |
| America | UTC−5 | 09:00 |

Use `/timezone` to select your local time zone or supply an IANA name such as `/timezone Asia/Tokyo` or `/timezone America/New_York`. Local times automatically reflect daylight saving changes. Without a personal setting, the bot uses `DISPLAY_TIMEZONE`, which defaults to UTC.

Open `/notify` in a private chat. Choose 15, 30, 60, or 120 minutes before reset, or enter a custom time in the selected server's time zone. For example, `/notify 03:30` schedules a reminder 30 minutes before reset. Times after 04:00 apply to the following reset. Use `/notify off` to disable reminders.

Reminders are off by default. Each user has a separate schedule that survives restarts. Reminders work without a profile and arrive regardless of game activity. The bot skips a missed reminder if it is at least five minutes late or the reset has already occurred.

## Configuration for Docker or manual installation

1. Open [@BotFather](https://t.me/BotFather), send `/newbot`, and choose a name and a unique username ending in `bot`.
2. Copy `.env.example` to `.env` in the project root. Use `cp .env.example .env` on Linux or `Copy-Item .env.example .env` in PowerShell.
3. Set `BOT_TOKEN` to the token you received. Keep the file private. No other secrets are required. Run one instance per token and make sure no webhook is active.
4. Keep the remaining defaults or adjust the settings below.

| Setting | Purpose |
|---|---|
| `CHECK_INTERVAL_MINUTES` | Interval between scheduled checks |
| `CACHE_TTL_SECONDS` | Cache lifetime |
| `REQUEST_TIMEOUT_SECONDS` | Timeout for a single check |
| `MAX_CONCURRENT_REQUESTS` | Maximum simultaneous checks |
| `MAX_PROFILES_PER_USER` | Subscription limit per user |
| `DISPLAY_TIMEZONE` | Default IANA time zone for display only |
| `LOG_LEVEL` | Logging verbosity |

## Docker Compose

Run these commands from the directory containing `.env`.

```sh
docker compose up -d --build
docker compose logs -f bot
```

The container runs migrations on startup. With the default `DATABASE_URL`, SQLite stores its database in the named volume `tracker-data`. Use `docker compose down` to stop the stack. **Adding `-v` deletes the volume.** The restart policy is `unless-stopped`. No inbound ports are required.

## Local development

Install Python 3.12 or later and pip. From the project root, create a virtual environment with `python -m venv .venv`. Activate it with `. .venv/bin/activate` on Linux or `.venv\Scripts\Activate.ps1` in PowerShell. Ensure the `data` directory exists before creating a database.

```sh
python -m pip install -e ".[test]"
alembic upgrade head
alembic current
python -m app.main
```

Logs appear in the terminal. Press Ctrl+C to stop the bot. After updating, run `alembic upgrade head` again before starting the application.

## Using the Telegram menu

Send `/start` once. Use **English / Русский** to choose your language. English is the default. The bot remembers your choice for menus and reminders. Select **My UID → Save UID** and send your 9- or 10-digit Genshin Impact UID. It appears on your personal menu until you change or remove it. This manually entered value is separate from the HoYoLAB ID and cannot verify a profile or unlock statistics.

Use **My profiles** to choose a subscription, then **Update** to check it. All settings are available through buttons. When prompted, send a profile reference, UID, custom time, or time zone as a regular message. The commands below remain available as shortcuts.

## Telegram commands

| Command | Action |
|---|---|
| `/start`, `/help` | Open the menu or read the help and limitations |
| `/notify` | Configure daily reset reminders |
| `/server` | Choose a server for reminders |
| `/timezone` | Set your display time zone |
| `/id` | Show your Telegram ID |
| `/add` | Submit a [HoYoLAB profile URL](https://www.hoyolab.com/accountCenter/postList?id=103047195) or a numeric HoYoLAB ID. The bot always interprets a number as a HoYoLAB ID, even if it resembles a game UID. |
| `/list` | List your subscriptions and available actions |
| `/check 1` | Check subscription number 1 from `/list` |
| `/history 1 30` | Show 30 game days of history for subscription 1. The default is 7 days. |
| `/remove 1` | Ask for confirmation before removing subscription 1 |

Omit the subscription number to select a profile from the menu. Users can access only their own subscriptions. Removing the last subscription deletes the profile and its history.

## Tests and diagnostics

```sh
python -m pytest -q
ruff check .
ruff format --check .
alembic check
```

Tests use temporary SQLite databases and mock both the provider and Telegram. The separate live diagnostic requires internet access and Chromium. Install Chromium's system libraries on Linux if needed.

```sh
python -m pip install -e ".[probe]"
python -m playwright install chromium
python scripts/probe_hoyolab.py 103047195
```

The script makes an anonymous GET request and opens public pages. Do not run it in a loop. If the response changes, verify the new structure before enabling collection. A different response code alone does not enable it.

## Database backups

For Docker with the default database path, choose an unused backup filename and run

```sh
docker compose stop bot
docker compose cp bot:/opt/tracker/data/tracker.db ./tracker-backup.db
docker compose start bot
```

For a local installation, shut down the app cleanly and copy `data/tracker.db`. To verify the copy, run

```sh
python -c "import sqlite3; print(sqlite3.connect('file:tracker-backup.db?mode=ro', uri=True).execute('PRAGMA integrity_check').fetchone())"
```

The expected result is `('ok',)`. Restrict access to backups because they contain Telegram IDs and subscriptions.
