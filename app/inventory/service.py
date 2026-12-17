"""Layanan persediaan dan opname online."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any
from uuid import UUID, uuid4

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class InventoryError(RuntimeError):
    """Operasi persediaan ditolak server."""


class InventoryService:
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
            raise InventoryError(f"Server persediaan menolak {name}.") from exc
        if isinstance(result, Mapping):
            return result
        if name == "get_stock_levels" and isinstance(result, list):
            return {"items": result}
        raise InventoryError(f"Respons {name} tidak valid.")

    def record_purchase(
        self,
        *,
        items: Sequence[Mapping[str, Any]],
        payment_account_code: str = "1-100",
        purchased_at: str | None = None,
        purchase_id: UUID | None = None,
        note_drive_file_id: UUID | None = None,
    ) -> Mapping[str, Any]:
        payload: dict[str, Any] = {
            "purchase_id": str(purchase_id or uuid4()),
            "payment_account_code": payment_account_code,
            "items": list(items),
        }
        if purchased_at:
            payload["purchased_at"] = purchased_at
        if note_drive_file_id:
            payload["note_drive_file_id"] = str(note_drive_file_id)
        return self._rpc("record_purchase", {"p_purchase": payload})

    def create_opname(
        self,
        *,
        items: Sequence[Mapping[str, Any]],
        opname_date: str,
        opname_type: str = "AD_HOC",
        reason: str,
        opname_id: UUID | None = None,
        news_drive_file_id: UUID | None = None,
    ) -> Mapping[str, Any]:
        payload: dict[str, Any] = {
            "opname_id": str(opname_id or uuid4()),
            "opname_date": opname_date,
            "opname_type": opname_type,
            "reason": reason,
            "items": list(items),
        }
        if news_drive_file_id:
            payload["news_drive_file_id"] = str(news_drive_file_id)
        return self._rpc("create_opname", {"p_opname": payload})

    def post_opname(self, opname_id: UUID) -> Mapping[str, Any]:
        return self._rpc("post_opname", {"p_opname_id": str(opname_id)})

    def get_stock_levels(self, *, low_only: bool = False) -> Mapping[str, Any]:
        try:
            result = self._gateway.rpc(
                "get_stock_levels",
                {"p_low_only": low_only},
                context=self._context,
            )
        except SupabaseError as exc:
            raise InventoryError("Server persediaan menolak get_stock_levels.") from exc
        if isinstance(result, list):
            return {"items": result}
        if isinstance(result, Mapping):
            return result
        raise InventoryError("Respons get_stock_levels tidak valid.")