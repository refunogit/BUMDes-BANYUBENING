from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID

import pytest

from app.auth.models import AuthResult, AuthStatus, DeviceInfo
from app.auth.service import LogoutBlocked
from app.config import Settings
from app.main import DesktopApi
from app.shell import GlobalShell, LockScreenController, OfflineGuard, ShellLockedError


def make_settings() -> Settings:
    return Settings(
        environment="test",
        supabase_url="https://supabase.example.test",
        supabase_anon_key="secret-anon-key",
    )


def test_offline_guard_locks_official_writes_but_keeps_drafts_safe() -> None:
    guard = OfflineGuard()
    guard.require_online("Posting")

    result = guard.set_online(False)

    assert result["online"] is False
    assert result["save_locked"] is True
    assert result["sync_pending"] is True
    assert guard.banner_visible is True
    with pytest.raises(ShellLockedError, match="Draf lokal tetap aman"):
        guard.require_online("Posting")

    recovered = guard.set_online(True)
    assert recovered["recovered"] is True
    assert guard.recovery_count == 1
    assert guard.banner_visible is False
    assert guard.sync_pending is True
    guard.mark_synced()
    assert guard.sync_pending is False


def test_lock_screen_idle_min_one_minute_and_unlock_verifier() -> None:
    lock = LockScreenController()
    assert lock.set_idle_limit(0) == 1
    assert lock.tick_idle(59.9) is False
    assert lock.tick_idle(0.2) is True
    assert lock.locked is True
    assert "1 menit" in lock.lock_reason

    lock._verifier = lambda secret: secret == "rahasia"
    assert lock.unlock("salah") is False
    assert lock.failed_attempts == 1
    assert lock.unlock("rahasia") is True
    assert lock.locked is False
    assert lock.failed_attempts == 0


def test_global_shell_requires_online_and_unlocked() -> None:
    shell = GlobalShell()
    shell.require_official_write()
    shell.lock_screen.lock("Uji")
    with pytest.raises(ShellLockedError, match="Kunci Layar"):
        shell.require_official_write()
    shell.lock_screen.locked = False
    shell.offline.set_online(False)
    with pytest.raises(ShellLockedError, match="offline"):
        shell.require_official_write()
    shell.offline.set_online(True)
    assert shell.recover(lambda: True) == {"status": "ONLINE", "synced": True}
    assert shell.offline.sync_pending is False


def test_desktop_api_dashboard_offline_and_device_contract() -> None:
    class FakeAuth:
        def list_devices(self):
            return (
                DeviceInfo(
                    id=UUID(int=1),
                    computer_name="KASIR-PC",
                    last_seen_at="2026-12-17T10:00:00Z",
                    is_current=True,
                ),
            )

        def revoke_device(self, device_id):
            return ()

        def logout(self, *, confirm_offline_local_draft=False):
            if not confirm_offline_local_draft:
                raise LogoutBlocked("Konfirmasi draf lokal.")
            return "Logout lokal selesai."

    api = DesktopApi(make_settings(), auth_service=FakeAuth())  # type: ignore[arg-type]
    dashboard = api.get_dashboard()
    assert [card["key"] for card in dashboard["primary"]] == [
        "lancar",
        "hutang",
        "total",
        "kas",
    ]
    assert len(dashboard["secondary"]) == 4

    assert api.set_online(False)["save_locked"] is True
    assert api.require_official_write("Posting")["allowed"] is False
    assert api.set_online(True)["online"] is True
    assert api.lock_screen()["locked"] is True
    assert api.unlock_screen("wrong")["unlocked"] is False
    assert api.list_devices()["devices"][0]["computer_name"] == "KASIR-PC"
    assert api.revoke_device(str(UUID(int=1)))["status"] == "OK"
    assert api.logout()["status"] == "CONFIRM_LOCAL_DRAFT"
    assert api.logout(confirm_offline_local_draft=True)["status"] == "SIGNED_OUT"


def test_ui_shell_has_offline_lock_devices_bell_and_logout() -> None:
    root = Path(__file__).resolve().parents[1]
    html = (root / "app" / "ui" / "index.html").read_text()
    javascript = (root / "app" / "ui" / "static" / "app.js").read_text()

    for element_id in (
        "offline-banner",
        "lock-overlay",
        "logout-modal",
        "devices-modal",
        "bell-badge",
        "notification-banner",
        "notification-panel",
        "primary-cards",
    ):
        assert f'id="{element_id}"' in html
    assert "bannerRemaining = 4000" in javascript
    assert "bannerHovered = true" in javascript
    assert 'addEventListener("offline"' in javascript
    assert 'addEventListener("online"' in javascript
    assert "99+" in javascript
    assert "http://" not in javascript
