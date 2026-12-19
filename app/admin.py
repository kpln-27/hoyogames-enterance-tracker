"""Local administration for the systemd installation."""

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from getpass import getpass
from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import TelegramNotFound, TelegramUnauthorizedError

from app.core.schedule import check_times
from app.providers.hoyolab.auth import session_secret

SESSION_FILE = Path("/etc/hoyolab-tracker/hoyolab.json")
AUTH = "HOYOLAB_AUTH_ENABLED"
TIMES = "STATS_CHECK_TIMES_UTC"

CONFIG = Path("/etc/hoyolab-tracker.env")
UNIT = "hoyolab-tracker.service"
ACCESS = "ALLOWED_TELEGRAM_IDS"


def read_value(key):
    if not CONFIG.exists():
        return None
    values = [
        line.partition("=")[2]
        for line in CONFIG.read_text(encoding="utf-8").splitlines()
        if line.startswith(key + "=")
    ]
    return values[-1] if values else None


def save(key, value):
    lines = CONFIG.read_text(encoding="utf-8").splitlines() if CONFIG.exists() else []
    lines = [line for line in lines if not line.startswith(key + "=")]
    if value is not None:
        lines.append(f"{key}={value}")
    private_write(CONFIG, "\n".join(lines) + "\n")


def private_write(destination, content):
    with tempfile.NamedTemporaryFile(
        mode="w", dir=destination.parent, encoding="utf-8", delete=False
    ) as file:
        path = Path(file.name)
        try:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
            file.close()
            os.replace(path, destination)
        finally:
            path.unlink(missing_ok=True)


async def verify(token):
    async with Bot(token) as bot:
        return (await bot.get_me(request_timeout=15)).username


def change_token(setup=False):
    previous = read_value("BOT_TOKEN")
    while True:
        hint = (
            "Enter to keep the current token"
            if setup and previous
            else "Enter to cancel"
        )
        token = getpass(
            f"Paste the Telegram bot token from @BotFather and press Enter (input is hidden, {hint}): "
        )
        if not token:
            if not setup or not previous:
                return False
            token = previous
        if not re.fullmatch(r"[0-9]+:[a-zA-Z0-9_-]+", token):
            print("Invalid token format.")
            continue
        try:
            username = asyncio.run(verify(token))
        except (TelegramUnauthorizedError, TelegramNotFound):
            print("Telegram rejected the token. Try again.")
            continue
        except Exception:  # noqa: BLE001 - never display token or request URL
            print("Could not verify the token with Telegram. Settings are unchanged.")
            return False
        print(f"Telegram verified @{username}.")
        if (
            previous
            and token.partition(":")[0] != previous.partition(":")[0]
            and input(
                "This token belongs to another bot. Reuse the current database and subscriptions? [yes/no] "
            )
            .strip()
            .lower()
            != "yes"
        ):
            return False
        save("BOT_TOKEN", token)
        return True


def parse_ids(value):
    parts = re.split(r"[\s,]+", value.strip())
    if not all(re.fullmatch(r"[1-9][0-9]{0,15}", p) and int(p) < 2**52 for p in parts):
        raise ValueError
    return sorted({int(p) for p in parts})


def access_label():
    value = read_value(ACCESS)
    if value is None:
        return "Everyone"
    try:
        ids = json.loads(value)
        if not isinstance(ids, list) or any(type(i) is not int or i <= 0 for i in ids):
            raise ValueError
    except ValueError:
        return "Invalid ID list. Enter the list again."
    return "Allowed IDs: " + ", ".join(map(str, ids)) if ids else "No users allowed"


def access():
    print(
        frame(
            "Access control",
            ["1  Allow selected IDs only", "2  Allow everyone", "0  Back"],
        )
    )
    action = input("Choose an option: ").strip()
    if action == "1":
        print(
            "Users can send /id in a private chat with the bot to find their Telegram ID."
        )
        value = input(
            "Enter all allowed IDs separated by spaces or commas (Enter to cancel): "
        )
        if not value.strip():
            return False
        try:
            ids = parse_ids(value)
        except ValueError:
            print("Use positive numeric Telegram IDs. The list is unchanged.")
            return False
        print("Only these IDs will have access: " + ", ".join(map(str, ids)))
        setting = json.dumps(ids, separators=(",", ":"))
    elif action == "2":
        print("All users will have access.")
        setting = None
    else:
        return False
    if input("Apply changes? [yes/no] ").strip().lower() != "yes":
        return False
    save(ACCESS, setting)
    return True


def control(action):
    subprocess.run(["systemctl", action, UNIT], check=True)


def status(query):
    return (
        subprocess.run(["systemctl", query, "--quiet", UNIT], check=False).returncode
        == 0
    )


def frame(title, items):
    width = max(24, min(56, shutil.get_terminal_size().columns - 5))
    rule = "─" * (width + 2)
    lines = ["┌" + rule + "┐", "│ " + title.center(width) + " │", "├" + rule + "┤"]
    for item in items:
        if not item:
            lines.append("├" + rule + "┤")
            continue
        lines.extend(
            "│ " + line.ljust(width) + " │" for line in textwrap.wrap(item, width)
        )
    return "\n".join([*lines, "└" + rule + "┘"])


REPOSITORY = "https://github.com/kpln-27/hoyogames-enterance-tracker.git"


def update():
    print(
        frame(
            "Update",
            [
                "1  Download main from GitHub",
                "2  Use a local release directory",
                "0  Back",
            ],
        )
    )
    option = input("Choose an option: ").strip()
    if option not in ("1", "2"):
        return
    with tempfile.TemporaryDirectory(prefix="hoyo-update-") as temp:
        if option == "1":
            if not shutil.which("git"):
                print("Install Git or use a local release directory.")
                return
            source = Path(temp) / "release"
            subprocess.run(
                [
                    "git",
                    "clone",
                    "--depth",
                    "1",
                    "--branch",
                    "main",
                    REPOSITORY,
                    str(source),
                ],
                check=True,
            )
            revision = subprocess.check_output(
                ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
            ).strip()
            print(f"Source: {REPOSITORY} at {revision}")
        else:
            location = input("Absolute path to the unpacked release: ").strip()
            if not Path(location).is_absolute():
                return
            source = Path(location).resolve()
            print(f"Source: {source}")
        installer = source / "install.sh"
        if not installer.is_file() or "--update" not in installer.read_text(
            encoding="utf-8"
        ):
            print("This release does not support in-place updates.")
            return
        if (
            input("Run this trusted release as root? [yes/no] ").strip().lower()
            != "yes"
        ):
            return
        subprocess.run(
            ["/bin/bash", str(installer), "--update"], check=True, cwd=source
        )
        raise SystemExit(0)


def auth_menu():
    print(
        frame(
            "HoYoLAB operator session",
            [
                "Use only a dedicated account you own. Avoid your main game account. Never use another person's session.",
                "Get authorization for automated collection before enabling. Check Telegram access in option 7.",
                "Only public game statistics are processed. Never share cookies through Telegram.",
                "1  Configure or replace session",
                "2  Disable and erase session",
                "0  Back",
            ],
        )
    )
    option = input("Choose an option: ").strip()
    if option == "2":
        if (
            input("Disable checks and erase the session? [yes/no] ").strip().lower()
            != "yes"
        ):
            return False
        save(AUTH, "false")
        private_write(SESSION_FILE, "{}\n")
        return True
    if option != "1":
        return False
    if read_value(ACCESS) is None:
        print(
            "Warning: Telegram access is open to everyone. All users can use the operator session for public checks."
        )
    if (
        input("I own this session and have permission for automated access [yes/no]: ")
        .strip()
        .lower()
        != "yes"
    ):
        return False
    values = {}
    for name in ("ltuid_v2", "ltoken_v2", "ltmid_v2"):
        suffix = " (optional)" if name == "ltmid_v2" else ""
        value = getpass(f"{name}{suffix} (hidden, press Enter): ").strip()
        if value:
            values[name] = value
    raw = json.dumps(values)
    try:
        if session_secret(raw) is None:
            return False
    except ValueError:
        print("Invalid fields. Session unchanged.")
        return False
    private_write(SESSION_FILE, raw + "\n")
    save(AUTH, "true")
    print(
        "Session saved locally. No network test performed. Use Update in Telegram to check a profile."
    )
    return True


def schedule_menu():
    raw = input(
        "Daily UTC times, e.g. 02:50,03:10. Type off for manual only or press Enter to cancel: "
    ).strip()
    if not raw:
        return False
    try:
        times = check_times("" if raw.lower() == "off" else raw)
    except ValueError as exc:
        print(str(exc))
        return False
    save(TIMES, ",".join(times) if times else None)
    return True


def menu():
    actions = {"1": "start", "2": "stop", "3": "restart", "4": "enable", "5": "disable"}
    while True:
        print(
            frame(
                "HoYoLAB Tracker",
                [
                    "Service: " + ("Running" if status("is-active") else "Stopped"),
                    "Start at boot: "
                    + ("Enabled" if status("is-enabled") else "Disabled"),
                    "Access: " + access_label(),
                    "HoYoLAB: "
                    + ("Configured" if read_value(AUTH) == "true" else "Off"),
                    "Statistics (UTC): " + (read_value(TIMES) or "Manual only"),
                    "",
                    "1  Start service",
                    "2  Stop service",
                    "3  Restart service",
                    "4  Enable startup at boot",
                    "5  Disable startup at boot",
                    "",
                    "6  Change Telegram bot token",
                    "7  Manage access by Telegram ID",
                    "8  View recent logs",
                    "9  Update",
                    "10 HoYoLAB authentication",
                    "11 Statistics schedule (UTC)",
                    "",
                    "0  Exit",
                ],
            )
        )
        option = input("Choose an option: ").strip()
        try:
            if option == "0":
                return
            if option in actions:
                control(actions[option])
            elif option == "9":
                update()
            elif option == "8":
                subprocess.run(
                    ["journalctl", "--no-pager", "-u", UNIT, "-n", "30"], check=True
                )
            elif option in ("6", "7", "10", "11"):
                if {
                    "6": change_token,
                    "7": access,
                    "10": auth_menu,
                    "11": schedule_menu,
                }[option]():
                    print("Settings saved. Applying changes if the service is running.")
                    control("try-restart")
            else:
                print("Select an option from the menu.")
        except (subprocess.CalledProcessError, OSError, UnicodeError):
            print("Command failed. Check the service logs.")


def main():
    if os.geteuid() != 0:
        raise SystemExit("Run sudo hoyoctl")
    if not sys.stdin.isatty():
        raise SystemExit("Open this menu in an interactive terminal.")
    try:
        if sys.argv[1:] == ["--setup"]:
            if not change_token(setup=True):
                raise SystemExit("Installation canceled.")
        else:
            menu()
    except (KeyboardInterrupt, EOFError):
        raise SystemExit(130) from None


if __name__ == "__main__":
    main()
