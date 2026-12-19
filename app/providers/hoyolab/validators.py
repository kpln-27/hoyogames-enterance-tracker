import re

from app.core.exceptions import InputError


def profile_id(value: str) -> str:
    match = re.fullmatch(
        r"(?:https://(?:www\.)?hoyolab\.com/accountCenter(?:/postList)?\?id=)?([1-9][0-9]{0,18})",
        value.strip(),
    )
    if not match:
        raise InputError(
            "Нужна ссылка вида https://www.hoyolab.com/accountCenter/postList?id=123 или числовой ID HoYoLAB."
        )
    return match[1]


def profile_url(value):
    return "https://www.hoyolab.com/accountCenter/postList?id=" + profile_id(value)
