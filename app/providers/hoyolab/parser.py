import json

from app.core.exceptions import SourceError


def diagnose(body: bytes):
    try:
        data = json.loads(body)
    except (ValueError, RecursionError):
        data = None
    if isinstance(data, dict) and data.get("retcode") == 10001:
        raise SourceError(code="login_required")
    raise SourceError(code="unverified_schema")
