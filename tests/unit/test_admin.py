from unittest.mock import AsyncMock, Mock

import pytest

from app import admin
from app.config import Settings


@pytest.fixture
def config(monkeypatch, tmp_path):
    path = tmp_path / "settings.env"
    monkeypatch.setattr(admin, "CONFIG", path)
    admin.save("BOT_TOKEN", "123:old")
    admin.save(admin.ACCESS, "[7,8]")
    return path


def test_rotate(config, monkeypatch, capsys):
    monkeypatch.setattr(admin, "getpass", lambda _: "123:new")
    monkeypatch.setattr(admin, "verify", AsyncMock(return_value="example"))
    assert admin.change_token()
    assert admin.read_value("BOT_TOKEN") == "123:new"
    assert "123:new" not in capsys.readouterr().out
    cfg = Settings(_env_file=config)
    assert cfg.permits(7) and not cfg.permits(9)


def test_rejected(config, monkeypatch):
    monkeypatch.setattr(admin, "getpass", lambda _: "123:new")
    monkeypatch.setattr(admin, "verify", AsyncMock(side_effect=TimeoutError))
    assert not admin.change_token()
    assert admin.read_value("BOT_TOKEN") == "123:old"


def test_menu(config, monkeypatch):
    monkeypatch.setattr(admin, "status", lambda _: False)
    commands = Mock()
    monkeypatch.setattr(admin, "control", commands)
    monkeypatch.setattr(
        "builtins.input", Mock(side_effect=["7", "1", "42, 42 17", "yes", "0"])
    )
    admin.menu()
    commands.assert_called_once_with("try-restart")
    assert admin.read_value(admin.ACCESS) == "[17,42]"
    assert admin.read_value("BOT_TOKEN") == "123:old"
    monkeypatch.setattr("builtins.input", Mock(side_effect=["2", "yes"]))
    assert admin.access()
    assert Settings(_env_file=config).permits(999)


@pytest.mark.parametrize(
    "value", ["-1", "0", "username", "1,abc", "123\nBOT_TOKEN=5", ""]
)
def test_invalid(value):
    with pytest.raises(ValueError):
        admin.parse_ids(value)
