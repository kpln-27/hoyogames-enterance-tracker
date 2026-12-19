from datetime import UTC
from html import escape
from zoneinfo import ZoneInfo

from app.core.enums import Status as S

INTRO = """Я сравниваю число активных дней в Genshin Impact. Сейчас HoYoLAB требует вход для просмотра статистики. Можно сохранить ссылку, но подтвердить профиль и начать наблюдения пока нельзя.\n\nЕжедневный сброс в 04:00 по времени сервера. Выберите регион через /server. Включите напоминание через /notify."""
HELP = """/add — сохранить профиль HoYoLAB
/list — мои подписки
/check 1 — проверить подписку №1
/history 1 7 — история за 7 или 30 игровых дней
/remove 1 — удалить после подтверждения
/timezone — выбрать личный часовой пояс
/server — выбрать сервер для напоминаний
/notify — настроить напоминание о сбросе
/id — узнать свой Telegram ID
/start — меню
/help — справка

Номер подписки указан в списке. Команды работают и без номера. Игровые сутки начинаются в 04:00 по серверу. Рост счётчика показывает изменение статистики. Время обнаружения может отличаться от времени входа. Неизменившийся счётчик не исключает вход в игру. Бот никогда не запрашивает пароль или cookies."""
LABEL = {
    S.ACTIVE_TODAY: "🟢 Активность сегодня обнаружена.",
    S.NO_ACTIVITY_DETECTED: "⚪ На момент проверки игровая активность сегодня не обнаружена.",
    S.INSUFFICIENT_DATA: "🟡 Недостаточно данных для вывода об активности.",
    S.PROFILE_PRIVATE: "🔴 Статистика скрыта.",
    S.PROFILE_NOT_FOUND: "🔴 Профиль не найден.",
    S.SOURCE_UNAVAILABLE: "🔴 Не удалось получить публичную статистику HoYoLAB. Последние сохранённые данные могут быть устаревшими.",
    S.STALE_DATA: "🔴 Данные устарели.",
    S.DATA_INCONSISTENT: "🔴 В статистике обнаружено противоречие.",
}


def title(p):
    return f"№{p.id} · {p.nickname or 'HoYoLAB ' + p.hoyolab_id}"[:60]


def render(report, zone):
    p, last, results = report
    result = results[-1][1]

    def time(t):
        return (
            t.replace(tzinfo=UTC).astimezone(ZoneInfo(zone)).strftime("%d.%m.%Y %H:%M")
            if t
            else "нет данных"
        )

    delta = f" ({result.delta:+d})" if result.delta is not None else ""
    lines = [
        f"🎮 {escape(p.game)} · №{p.id}",
        f"HoYoLAB: {escape(p.hoyolab_id)}",
        f"Игрок: {escape(p.nickname or '—')}",
        f"UID: {escape(p.game_uid or '—')}",
        f"Сервер: {escape(p.server or '—')}",
        "",
        LABEL[result.status],
    ]
    if result.status == S.ACTIVE_TODAY and p.availability_status != "OK":
        lines.append(LABEL[S(p.availability_status)])
    if not last:
        lines.append("Первое наблюдение ещё не получено.")
    lines.append(f"Активных дней: {last.active_days if last else '—'}{delta}")
    if result.detected:
        lines.append("Изменение обнаружено: " + time(result.detected))
    lines.append(
        f"Последняя успешная проверка: {time(p.last_successful_check_at)} ({escape(zone)})"
    )
    return "\n".join(lines)


def history(report):
    p, _, results = report
    if not p.server:
        return (
            LABEL[results[-1][1].status]
            + "\nСервер не определён. История пока недоступна."
        )
    lines = [
        escape(title(p)),
        "🟢 обнаружена · ⚪ не обнаружена\n🟡 мало данных · 🔴 недоступно",
    ]
    for day, result in reversed(results):
        lines.append(f"{LABEL[result.status][0]} {day:%d.%m.%Y}")
    return "\n".join(lines)
