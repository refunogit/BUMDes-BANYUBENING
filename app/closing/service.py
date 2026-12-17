"""Layanan tutup buku, grace, dan reopen online."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class ClosingError(RuntimeError):
    """Operasi tutup buku ditolak server."""


class ClosingService:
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

    def _rpc(self, name: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        try:
            result = self._gateway.rpc(name, payload, context=self._context)
        except SupabaseError as exc:
            raise ClosingError(f"Server tutup buku menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise ClosingError(f"Respons {name} tidak valid.")
        return result

    def close_month(self, *, year: int, month: int, force: bool = False) -> Mapping[str, Any]:
        return self._rpc(
            "run_monthly_closing",
            {"p_year": year, "p_month": month, "p_force": force},
        )

    def begin_year_end_grace(self, *, year: int) -> Mapping[str, Any]:
        return self._rpc("begin_year_end_grace", {"p_year": year})

    def close_year(self, *, year: int, force: bool = False) -> Mapping[str, Any]:
        return self._rpc(
            "run_yearly_closing",
            {"p_year": year, "p_force": force},
        )

    def reopen(
        self,
        *,
        period_id: UUID,
        reason: str,
        approval_password: str,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "reopen_period",
            {
                "p_period_id": str(period_id),
                "p_reason": reason,
                "p_approval_password": approval_password,
            },
        )

    def dashboard(self, *, year: int) -> Mapping[str, Any]:
        return self._rpc("get_closing_dashboard", {"p_year": year})