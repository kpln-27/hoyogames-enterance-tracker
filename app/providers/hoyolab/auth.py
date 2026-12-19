"""Operator-owned credentials only. Never accept these from Telegram."""

import json
import os
import re
from pathlib import Path

from pydantic import SecretStr


def session_secret(raw: str) -> SecretStr | None:
    try:
        values = json.loads(raw)
    except (ValueError, RecursionError):
        raise ValueError("Invalid HoYoLAB session file.") from None
    if values == {}:
        return None
    required = {"ltuid_v2", "ltoken_v2"}
    if (
        not isinstance(values, dict)
        or not required <= values.keys()
        or values.keys() - required - {"ltmid_v2"}
        or not all(
            isinstance(v, str) and re.fullmatch(r"[a-zA-Z0-9._~%+/=:-]{1,4096}", v)
            for v in values.values()
        )
        or not re.fullmatch("[1-9][0-9]{0,18}", values["ltuid_v2"])
    ):
        raise ValueError("Invalid HoYoLAB session fields.")
    return SecretStr("; ".join(f"{key}={value}" for key, value in values.items()))


def load_session(settings):
    if not settings.hoyolab_auth_enabled:
        return None
    directory = os.getenv("CREDENTIALS_DIRECTORY")
    path = (
        Path(directory) / "hoyolab.json" if directory else settings.hoyolab_session_file
    )
    try:
        if path is None or path.stat().st_size > 16384:
            raise ValueError
        session = session_secret(path.read_text(encoding="utf-8"))
        if session is None:
            raise ValueError
        return session
    except (OSError, ValueError):
        raise SystemExit(
            "HoYoLAB authentication is enabled but the session file is missing or invalid."
        ) from None
