from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.i18n import tr


def rows(*groups):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=tr(text), callback_data=data)
                for text, data in group
            ]
            for group in groups
        ]
    )


def buttons(*pairs):
    return rows(*[(pair,) for pair in pairs])


def menu(visible=True):
    groups = (
        [
            (("My profiles", "list"), ("Add profile", "add")),
            (("Check activity", "check"), ("Activity history", "history")),
            (("My UID", "uid"), ("Remove profile", "remove")),
        ]
        if visible
        else []
    )
    return rows(
        *groups,
        (("Games", "games"),),
        (("🌐 Choose server", "server"), ("Time zone", "timezone")),
        (("🔔 Reset reminders", "notify"),),
        (("English / Русский", "language"), ("Help", "help")),
        (("Telegram ID", "identity"),),
    )


def actions(pid):
    return buttons(
        ("Update", f"check:{pid}"),
        ("7-day history", f"history:{pid}:7"),
        ("30-day history", f"history:{pid}:30"),
        ("Remove profile", f"remove:{pid}"),
        ("Main menu", "start"),
    )
