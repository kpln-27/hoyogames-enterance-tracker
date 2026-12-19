import httpx
import pytest

from app.core.exceptions import InputError, SourceError
from app.providers.hoyolab.http_client import card
from app.providers.hoyolab.parser import diagnose
from app.providers.hoyolab.validators import profile_id


@pytest.mark.parametrize(
    "ref",
    [
        "https://www.hoyolab.com@localhost/accountCenter?id=1",
        "https://www.hoyolab.com.evil/accountCenter?id=1",
        "http://127.0.0.1",
        "file:///etc/passwd",
        "0",
        "123?",
        "https://www.hoyolab.com/accountCenter?id=1&id=2",
        "１２３",
    ],
)
def test_invalid(ref):
    with pytest.raises(InputError):
        profile_id(ref)


@pytest.mark.parametrize(
    ("status", "body", "code"),
    [
        (302, b"", "302"),
        (429, b"", "429"),
        (200, b'{"retcode":10001}', "login_required"),
        (200, b"<html>active_day_number</html>", "unverified_schema"),
        (200, b"{}", "unverified_schema"),
        (0, b"", "network"),
    ],
)
async def test_http(status, body, code):
    def respond(req):
        assert req.url.host == "bbs-api-os.hoyolab.com"
        assert "cookie" not in req.headers and "authorization" not in req.headers
        if not status:
            raise httpx.ReadTimeout("timeout")
        return httpx.Response(
            status,
            content=body,
            headers={"Location": "http://localhost", "Retry-After": "120"},
        )

    with pytest.raises(SourceError) as err:
        diagnose(await card("123", transport=httpx.MockTransport(respond)))
    assert err.value.code == code
    if status == 429:
        assert err.value.retry_after == 120
