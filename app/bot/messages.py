from datetime import UTC
from html import escape
from zoneinfo import ZoneInfo

from app.core.enums import Status as S
from app.core.i18n import tr

LABEL = {
    S.ACTIVE_TODAY: "🟢 Activity detected today.",
    S.NO_ACTIVITY_DETECTED: "⚪ No activity detected today as of the latest check.",
    S.INSUFFICIENT_DATA: "🟡 Not enough data to determine activity.",
    S.PROFILE_PRIVATE: "🔴 Profile statistics are private.",
    S.PROFILE_NOT_FOUND: "🔴 Profile not found.",
    S.SOURCE_UNAVAILABLE: "🔴 Public HoYoLAB statistics are unavailable. Saved data may be out of date.",
    S.STALE_DATA: "🔴 The data is out of date.",
    S.DATA_INCONSISTENT: "🔴 The statistics are inconsistent.",
}


def title(p):
    return f"#{p.id} · {p.game} · {p.nickname or 'HoYoLAB ' + p.hoyolab_id}"[:60]


def render(report, zone):
    p, last, results = report
    result = results[-1][1]

    def time(t):
        return (
            t.replace(tzinfo=UTC).astimezone(ZoneInfo(zone)).strftime("%d.%m.%Y %H:%M")
            if t
            else tr("No data")
        )

    delta = f" ({result.delta:+d})" if result.delta is not None else ""
    lines = [
        f"🎮 {escape(p.game)} · #{p.id}",
        f"HoYoLAB: {escape(p.hoyolab_id)}",
        f"{tr('Player')}: {escape(p.nickname or '—')}",
        f"UID: {escape(p.game_uid or '—')}",
        f"{tr('Server')}: {escape(p.server or '—')}",
        "",
        tr(LABEL[result.status]),
    ]
    if result.status == S.ACTIVE_TODAY and p.availability_status != "OK":
        lines.append(tr(LABEL[S(p.availability_status)]))
    if not last:
        lines.append(tr("No observations yet."))
    lines.append(f"{tr('Active days')}: {last.active_days if last else '—'}{delta}")
    if result.detected:
        lines.append(tr("Change detected") + ": " + time(result.detected))
    lines.append(
        f"{tr('Last successful check')}: {time(p.last_successful_check_at)} ({escape(zone)})"
    )
    return "\n".join(lines)


def history(report):
    p, _, results = report
    if not p.server:
        return (
            tr(LABEL[results[-1][1].status])
            + "\n"
            + tr("The server is unknown. History is unavailable.")
        )
    lines = [
        escape(title(p)),
        tr(
            "🟢 Activity detected · ⚪ No activity detected\n🟡 Insufficient data · 🔴 Unavailable"
        ),
    ]
    for day, result in reversed(results):
        lines.append(f"{LABEL[result.status][0]} {day:%d.%m.%Y}")
    return "\n".join(lines)
