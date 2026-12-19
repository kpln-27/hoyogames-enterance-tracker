from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def buttons(*pairs):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data=data)]
            for text, data in pairs
        ]
    )


menu = buttons(
    ("Проверить активность", "check"),
    ("Добавить профиль", "add"),
    ("Мои профили", "list"),
    ("История активности", "history"),
    ("🌐 Выбрать сервер", "server"),
    ("🔔 Напоминания о сбросе", "notify"),
    ("Удалить профиль", "remove"),
)


def actions(pid):
    return buttons(
        ("Проверить активность", f"check:{pid}"),
        ("История за 7 дней", f"history:{pid}:7"),
        ("История за 30 дней", f"history:{pid}:30"),
        ("Удалить профиль", f"remove:{pid}"),
        ("Главное меню", "start"),
    )
