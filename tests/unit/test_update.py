from unittest.mock import Mock

import pytest

from app import admin


def test_frame():
    rows = admin.frame(
        "Menu", ["1 Start", "", "9 Update", "Access: " + "1234, " * 30]
    ).splitlines()
    assert len({len(row) for row in rows}) == 1
    assert rows[0].startswith("┌") and rows[-1].endswith("┘")


@pytest.mark.parametrize("confirm", ["yes", "no"])
def test_local_update(tmp_path, monkeypatch, confirm):
    script = tmp_path / "install.sh"
    script.write_text("# --update", encoding="utf-8")
    run = Mock()
    monkeypatch.setattr(admin.subprocess, "run", run)
    monkeypatch.setattr(
        "builtins.input", Mock(side_effect=["2", str(tmp_path), confirm])
    )
    if confirm == "yes":
        with pytest.raises(SystemExit) as result:
            admin.update()
        assert result.value.code == 0
        run.assert_called_once_with(
            ["/bin/bash", str(script), "--update"], check=True, cwd=tmp_path
        )
    else:
        admin.update()
        run.assert_not_called()
