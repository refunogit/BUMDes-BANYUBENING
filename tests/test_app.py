from __future__ import annotations

import json
from pathlib import Path

from app.config import Settings
from app.main import DesktopApi, main


def test_desktop_api_does_not_expose_secret() -> None:
    settings = Settings(
        environment="test",
        supabase_url="https://supabase.example.test",
        supabase_anon_key="secret-anon-key",
    )

    status = DesktopApi(settings).get_status()

    assert status["phase"] == "P19"
    assert status["configured"] is True
    assert status["online_required"] is True
    assert "secret-anon-key" not in json.dumps(status)


def test_main_check_without_webview(tmp_path: Path, capsys) -> None:
    env_file = tmp_path / "empty.env"
    env_file.write_text("")

    result = main(["--check", "--env-file", str(env_file)])

    assert result == 0
    output = json.loads(capsys.readouterr().out)
    assert output["configured"] is False
    assert output["online_required"] is True


def test_ui_has_no_remote_cdn_or_font() -> None:
    root = Path(__file__).resolve().parents[1]
    html = (root / "app" / "ui" / "index.html").read_text()
    javascript = (root / "app" / "ui" / "static" / "app.js").read_text()

    assert "https://cdn" not in html
    assert "fonts.googleapis.com" not in html
    assert "http://" not in javascript
