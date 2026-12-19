from unittest.mock import Mock

import pytest

from app import admin
from app.config import Settings
from app.core.schedule import check_times
from app.providers.hoyolab.auth import load_session, session_secret


@pytest.mark.parametrize(
    "bad",
    [
        "not-json",
        '{"ltuid_v2":"1","ltoken_v2":"a;b"}',
        '{"password":"x"}',
        '{"ltoken_v2":"t"}',
        "[]",
    ],
)
def test_secret(bad):
    with pytest.raises(ValueError):
        session_secret(bad)


def test_auth(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(admin, "CONFIG", tmp_path / "app.env")
    monkeypatch.setattr(admin, "SESSION_FILE", tmp_path / "hoyolab.json")
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(tmp_path))
    monkeypatch.setattr("builtins.input", Mock(side_effect=["1", "yes", "2", "yes"]))
    monkeypatch.setattr(admin, "getpass", Mock(side_effect=["12", "fake-session", ""]))
    assert admin.auth_menu()
    assert "fake-session" not in capsys.readouterr().out
    cfg = Settings(_env_file=admin.CONFIG)
    assert cfg.hoyolab_auth_enabled
    assert "fake-session" not in repr(load_session(cfg))
    assert "fake-session" not in admin.CONFIG.read_text()
    assert admin.auth_menu()
    assert not Settings(_env_file=admin.CONFIG).hoyolab_auth_enabled
    assert admin.SESSION_FILE.read_text().strip() == "{}"
    with pytest.raises(SystemExit):
        load_session(cfg)


def test_times():
    assert check_times(" 15:10,01:00,01:00") == ("01:00", "15:10")
    assert check_times("") == ()
    for bad in ["*", "25:10", "00:60", "24:00", "1:00", "01:00,"]:
        with pytest.raises(ValueError):
            check_times(bad)
