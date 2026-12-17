from __future__ import annotations

from uuid import UUID

from app.auth.models import Session
from app.notifications import BANNER_DURATION_SECONDS, BellBadgeState, NotificationService


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "get_notifications":
            return {
                "rows": [],
                "unread_count": 120,
                "badge": "99+",
                "server_time": "2026-12-17T10:00:00+00:00",
            }
        if name == "create_notification":
            return {"status": "OK", "id": str(UUID(int=1))}
        if name == "mark_notification_read":
            return {"status": "OK", "marked": 1}
        if name == "mark_all_notifications_read":
            return {"status": "OK", "marked": 3, "unread_count": 0, "badge": "0"}
        return {}


def test_bell_banner_four_seconds_hover_pause_and_badge_99_plus() -> None:
    bell = BellBadgeState()
    assert bell.badge_visible is False

    new_count = bell.ingest(
        [
            {"id": "n3", "title": "Terbaru", "is_read": False},
            {"id": "n2", "title": "Tengah", "is_read": False},
            {"id": "n1", "title": "Pertama", "is_read": False},
        ]
    )
    assert new_count == 3
    assert bell.unread_count == 3
    assert bell.badge_text == "3"
    assert bell.banner_visible is True
    assert bell.banner_notification is not None
    assert bell.banner_notification["title"] == "Terbaru"
    assert bell.remaining_seconds == BANNER_DURATION_SECONDS

    bell.set_hovered(True)
    bell.tick(10)
    assert bell.remaining_seconds == 4.0
    bell.set_hovered(False)
    bell.tick(1.5)
    assert bell.remaining_seconds == 2.5
    assert abs(bell.countdown_fraction - 0.625) < 0.001
    bell.tick(2.5)
    assert bell.banner_visible is False
    assert bell.unread_count == 3

    bell.open_panel()
    assert bell.panel_open is True
    assert bell.banner_visible is False
    assert bell.unread_count == 3
    bell.mark_all_read()
    assert bell.badge_text == ""
    assert bell.badge_visible is False

    bell.ingest([{"id": f"bulk-{i}", "is_read": False} for i in range(120)])
    assert bell.unread_count == 120
    assert bell.badge_text == "99+"


def test_notification_service_sync_and_read_contract() -> None:
    gateway = FakeGateway()
    session = Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=2),
        email="kasir@example.test",
    )
    service = NotificationService(gateway, session=session, device_id=UUID(int=3))  # type: ignore[arg-type]

    result = service.sync(unread_only=True, since="2026-12-17T09:00:00+00:00")
    assert result["badge"] == "99+"
    assert service.last_server_time == "2026-12-17T10:00:00+00:00"
    assert service.create(category="SALE", title="Penjualan", body="Lunas")["status"] == "OK"
    assert service.mark_read(notification_id=UUID(int=1))["marked"] == 1
    assert service.mark_all_read()["unread_count"] == 0
    assert gateway.calls[0][1] == {
        "p_limit": 50,
        "p_before": None,
        "p_unread_only": True,
        "p_since": "2026-12-17T09:00:00+00:00",
    }
