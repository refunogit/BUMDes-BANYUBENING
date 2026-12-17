from __future__ import annotations

import pytest

from app.config import ConfigurationError, Settings


@pytest.fixture(autouse=True)
def clear_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "BUMDES_ENV",
        "BUMDES_SUPABASE_URL",
        "BUMDES_SUPABASE_ANON_KEY",
        "BUMDES_LOG_LEVEL",
        "BUMDES_GOOGLE_CLIENT_ID",
    ):
        monkeypatch.delenv(key, raising=False)


def test_settings_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BUMDES_ENV", "development")
    monkeypatch.setenv("BUMDES_SUPABASE_URL", "http://127.0.0.1:54321/")
    monkeypatch.setenv("BUMDES_SUPABASE_ANON_KEY", "anon-local")
    monkeypatch.setenv("BUMDES_LOG_LEVEL", "debug")

    settings = Settings.from_env(env_file=None)

    assert settings.supabase_url == "http://127.0.0.1:54321"
    assert settings.rest_url.endswith("/rest/v1")
    assert settings.auth_url.endswith("/auth/v1")
    assert settings.log_level == "DEBUG"
    assert settings.is_configured is True
    assert "anon-local" not in str(settings.public_status())


def test_production_rejects_plain_http(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BUMDES_ENV", "production")
    monkeypatch.setenv("BUMDES_SUPABASE_URL", "http://example.test")
    monkeypatch.setenv("BUMDES_SUPABASE_ANON_KEY", "anon")

    with pytest.raises(ConfigurationError, match="HTTPS"):
        Settings.from_env(env_file=None)


def test_invalid_url_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BUMDES_SUPABASE_URL", "bukan-url")
    with pytest.raises(ConfigurationError, match="URL"):
        Settings.from_env(env_file=None)


def test_placeholder_is_not_considered_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BUMDES_SUPABASE_URL", "http://127.0.0.1:54321")
    monkeypatch.setenv("BUMDES_SUPABASE_ANON_KEY", "ganti-dengan-anon-key-lokal")

    assert Settings.from_env(env_file=None).is_configured is False
