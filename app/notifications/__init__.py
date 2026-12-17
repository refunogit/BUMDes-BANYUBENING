"""Bell Badge 4 detik, hover-pause, dan log notifikasi tersinkron."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway

BANNER_DURATION_SECONDS = 4.0


class NotificationError(RuntimeError):
    """Log notifikasi tidak dapat disinkronkan."""


class NotificationService:
    def __init__(
        self,
        gateway: SupabaseGateway,
        *,
        session: Session,
        device_id: UUID,
    ) -> None:
        self._gateway = gateway
        self._context = RequestContext(
            access_token=session.access_token,
            device_id=device_id,
        )
        self.last_server_time: str | None = None

    def _rpc(self, name: str, payload: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        try:
            result = self._gateway.rpc(name, payload or {}, context=self._context)
        except SupabaseError as exc:
            raise NotificationError(f"Server notifikasi menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise NotificationError(f"Respons {name} tidak valid.")
        return result

    def sync(
        self,
        *,
        limit: int = 50,
        unread_only: bool = False,
        since: str | None = None,
        before: str | None = None,
    ) -> Mapping[str, Any]:
        result = self._rpc(
            "get_notifications",
            {
                "p_limit": limit,
                "p_before": before,
                "p_unread_only": unread_only,
                "p_since": since,
            },
        )
        server_time = result.get("server_time")
        if isinstance(server_time, str):
            self.last_server_time = server_time
        return result

    def create(
        self,
        *,
        category: str,
        title: str,
        body: str,
        payload: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "create_notification",
            {
                "p_category": category,
                "p_title": title,
                "p_body": body,
                "p_payload": dict(payload or {}),
            },
        )

    def mark_read(self, *, notification_id: UUID) -> Mapping[str, Any]:
        return self._rpc(
            "mark_notification_read",
            {"p_notification_id": str(notification_id)},
        )

    def mark_all_read(self) -> Mapping[str, Any]:
        return self._rpc("mark_all_notifications_read")


@dataclass(slots=True)
class BellBadgeState:
    unread_count: int = 0
    banner_visible: bool = False
    banner_notification: dict[str, Any] | None = None
    remaining_seconds: float = 0.0
    hovered: bool = False
    panel_open: bool = False
    ringing: bool = False
    seen_ids: set[str] = field(default_factory=set)

    @property
    def badge_text(self) -> str:
        if self.unread_count <= 0:
            return ""
        return "99+" if self.unread_count > 99 else str(self.unread_count)

    @property
    def badge_visible(self) -> bool:
        return self.unread_count > 0

    @property
    def countdown_fraction(self) -> float:
        if not self.banner_visible:
            return 0.0
        return max(0.0, min(1.0, self.remaining_seconds / BANNER_DURATION_SECONDS))

    def ingest(self, notifications: Sequence[Mapping[str, Any]]) -> int:
        """Masukkan feed terbaru; hanya id baru yang menaikkan badge/membuka banner."""

        new_count = 0
        for item in reversed(list(notifications)):
            notification_id = str(item.get("id", ""))
            if not notification_id or notification_id in self.seen_ids:
                continue
            self.seen_ids.add(notification_id)
            if bool(item.get("is_read", False)):
                continue
            self.unread_count += 1
            new_count += 1
            self.show_banner(dict(item))
        return new_count

    def show_banner(self, notification: Mapping[str, Any]) -> None:
        self.banner_notification = dict(notification)
        self.banner_visible = True
        self.remaining_seconds = BANNER_DURATION_SECONDS
        self.ringing = True

    def set_hovered(self, hovered: bool) -> None:
        self.hovered = hovered
        self.ringing = False

    def tick(self, elapsed_seconds: float) -> None:
        if not self.banner_visible or self.hovered:
            return
        self.ringing = False
        self.remaining_seconds = max(0.0, self.remaining_seconds - max(0.0, elapsed_seconds))
        if self.remaining_seconds <= 0:
            self.close_banner()

    def close_banner(self) -> None:
        self.banner_visible = False
        self.remaining_seconds = 0.0
        self.ringing = False

    def open_panel(self) -> None:
        self.panel_open = True
        self.close_banner()

    def close_panel(self) -> None:
        self.panel_open = False

    def apply_server_unread(self, unread_count: int) -> None:
        self.unread_count = max(0, int(unread_count))
        if self.unread_count == 0:
            self.close_banner()

    def mark_all_read(self) -> None:
        self.unread_count = 0
        self.close_banner()