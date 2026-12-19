"""Local administration for the systemd installation."""

import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
from getpass import getpass
from pathlib import Path

from aiogram import Bot
from aiogram.exceptions import TelegramNotFound, TelegramUnauthorizedError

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
    with tempfile.NamedTemporaryFile(
        mode="w", dir=CONFIG.parent, encoding="utf-8", delete=False
    ) as file:
        path = Path(file.name)
        try:
            file.write("\n".join(lines) + "\n")
            file.flush()
            os.fsync(file.fileno())
            file.close()
            os.replace(path, CONFIG)
        finally:
            path.unlink(missing_ok=True)


async def verify(token):
    async with Bot(token) as bot:
        return (await bot.get_me(request_timeout=15)).username


def change_token(setup=False):
    previous = read_value("BOT_TOKEN")
    while True:
        hint = "Enter — оставить прежний" if setup and previous else "Enter — отмена"
        token = getpass(f"API-токен Telegram от @BotFather ({hint}): ")
        if not token:
            if not setup or not previous:
                return False
            token = previous
        if not re.fullmatch(r"[0-9]+:[a-zA-Z0-9_-]+", token):
            print("Неверный формат токена.")
            continue
        try:
            username = asyncio.run(verify(token))
        except (TelegramUnauthorizedError, TelegramNotFound):
            print("Telegram отклонил токен. Повторите ввод.")
            continue
        except Exception:  # noqa: BLE001 - never display token or request URL
            print("Не удалось проверить токен через Telegram. Настройки не изменены.")
            return False
        print(f"Telegram подтвердил бота @{username}.")
        if (
            previous
            and token.partition(":")[0] != previous.partition(":")[0]
            and input(
                "Выбран другой бот. Использовать для него прежнюю базу и подписки? [да/нет] "
            )
            .strip()
            .lower()
            != "да"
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
        return "все пользователи"
    try:
        ids = json.loads(value)
        if not isinstance(ids, list) or any(type(i) is not int or i <= 0 for i in ids):
            raise ValueError
    except ValueError:
        return "ошибка в списке ID, задайте его заново"
    return "только ID " + ", ".join(map(str, ids)) if ids else "закрыт для всех"


def access():
    print("1 — Разрешить только указанным ID\n2 — Открыть всем\n0 — Назад")
    action = input("Выбор: ").strip()
    if action == "1":
        print("Пользователь может узнать свой ID командой /id в личном чате с ботом.")
        value = input(
            "Новый полный список ID через пробел или запятую (Enter — отмена): "
        )
        if not value.strip():
            return False
        try:
            ids = parse_ids(value)
        except ValueError:
            print("Нужны положительные числовые Telegram ID. Список не изменён.")
            return False
        print("Останутся только ID " + ", ".join(map(str, ids)))
        setting = json.dumps(ids, separators=(",", ":"))
    elif action == "2":
        print("Все пользователи получат доступ.")
        setting = None
    else:
        return False
    if input("Применить? [да/нет] ").strip().lower() != "да":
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


def menu():
    actions = {"1": "start", "2": "stop", "3": "restart", "4": "enable", "5": "disable"}
    while True:
        print(
            "\nHoYoLAB Tracker  •  "
            + ("работает" if status("is-active") else "не работает")
        )
        print("Автозапуск " + ("включён" if status("is-enabled") else "выключен"))
        print("Доступ — " + access_label())
        print("""1  Запустить          2  Остановить
3  Перезапустить
4  Включить автозапуск
5  Выключить автозапуск
6  Сменить токен Telegram
7  Настроить доступ по Telegram ID
8  Показать последние 30 записей журнала
0  Выход""")
        option = input("Выбор: ").strip()
        try:
            if option == "0":
                return
            if option in actions:
                control(actions[option])
            elif option == "8":
                subprocess.run(
                    ["journalctl", "--no-pager", "-u", UNIT, "-n", "30"], check=True
                )
            elif option in ("6", "7"):
                if (change_token if option == "6" else access)():
                    print("Настройки сохранены. Применяю к работающей службе.")
                    control("try-restart")
            else:
                print("Выберите пункт меню.")
        except subprocess.CalledProcessError:
            print("Команда завершилась с ошибкой. Проверьте журнал службы.")


def main():
    if os.geteuid() != 0:
        raise SystemExit("Выполните sudo hoyoctl")
    if not sys.stdin.isatty():
        raise SystemExit("Откройте меню в интерактивном терминале.")
    try:
        if sys.argv[1:] == ["--setup"]:
            if not change_token(setup=True):
                raise SystemExit("Установка прервана.")
        else:
            menu()
    except (KeyboardInterrupt, EOFError):
        raise SystemExit(130) from None


if __name__ == "__main__":
    main()
