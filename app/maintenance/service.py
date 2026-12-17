"""Klien prosedur cleaner server dan riwayat maintenance."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class CleanerError(RuntimeError):
    """Cleaner server menolak permintaan."""


class ServerCleanerService:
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

    def _rpc(self, name: str, payload: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        try:
            result = self._gateway.rpc(name, payload or {}, context=self._context)
        except SupabaseError as exc:
            raise CleanerError(f"Server cleaner menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise CleanerError(f"Respons {name} tidak valid.")
        return result

    def run_server_cleaner(self, *, notification_days: int = 30) -> Mapping[str, Any]:
        return self._rpc(
            "run_server_cleaner",
            {"p_notification_days": notification_days},
        )

    def record_local_run(
        self,
        *,
        files_deleted: int,
        bytes_freed: int,
        status: str = "COMPLETED",
        details: Mapping[str, Any] | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "record_cleaner_run",
            {
                "p_files_deleted": files_deleted,
                "p_bytes_freed": bytes_freed,
                "p_status": status,
                "p_details": dict(details or {}),
            },
        )

    def status(self) -> Mapping[str, Any]:
        return self._rpc("get_cleaner_status")