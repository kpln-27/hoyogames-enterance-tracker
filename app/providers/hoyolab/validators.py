import re

from app.core.exceptions import InputError


def profile_id(value: str) -> str:
    match = re.fullmatch(
        r"(?:https://(?:www\.)?hoyolab\.com/accountCenter(?:/postList)?\?id=)?([1-9][0-9]{0,18})",
        value.strip(),
    )
    if not match:
        raise InputError(
            "Send a profile URL such as https://www.hoyolab.com/accountCenter/postList?id=123 or a numeric HoYoLAB ID."
        )
    return match[1]


def profile_url(value):
    return "https://www.hoyolab.com/accountCenter/postList?id=" + profile_id(value)
