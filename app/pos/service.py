"""Layanan POS online; transaksi resmi hanya melalui RPC server."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class PosError(RuntimeError):
    """Operasi POS ditolak atau tidak dapat diproses server."""


class PosService:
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
            raise PosError(f"Server POS menolak operasi {name}.") from exc
        if not isinstance(result, Mapping):
            raise PosError(f"Respons {name} tidak valid.")
        return result

    def complete_sale(
        self,
        *,
        items: Sequence[Mapping[str, Any]],
        payments: Sequence[Mapping[str, Any]] = (),
        sale_id: UUID | None = None,
        sold_at: str | None = None,
        customer_name: str | None = None,
        due_date: str | None = None,
        discount_type: str = "NOMINAL",
        discount_value: Decimal | int | float | str = 0,
        discount_reason: str | None = None,
        note: str = "",
        stock_override_reason: str | None = None,
        stock_override_password: str | None = None,
    ) -> Mapping[str, Any]:
        payload: dict[str, Any] = {
            "sale_id": str(sale_id or uuid4()),
            "items": list(items),
            "payments": list(payments),
            "discount": {
                "type": discount_type,
                "value": str(discount_value),
                "reason": discount_reason,
            },
            "note": note,
        }
        if sold_at:
            payload["sold_at"] = sold_at
        if customer_name:
            payload["customer_name"] = customer_name
        if due_date:
            payload["due_date"] = due_date
        if stock_override_reason:
            payload["stock_override"] = {
                "reason": stock_override_reason,
                "password": stock_override_password,
            }
        return self._rpc("complete_sale", {"p_sale": payload})

    def hold_cart(self, payload: Mapping[str, Any], *, label: str = "") -> Mapping[str, Any]:
        return self._rpc("create_held_cart", {"p_label": label, "p_payload": dict(payload)})

    def delete_held_cart(self, held_cart_id: UUID) -> Mapping[str, Any]:
        return self._rpc("delete_held_cart", {"p_id": str(held_cart_id)})

    def void_sale(
        self,
        sale_id: UUID,
        *,
        reason: str,
        approval_password: str,
        void_date: str | None = None,
    ) -> Mapping[str, Any]:
        payload: dict[str, Any] = {
            "p_sale_id": str(sale_id),
            "p_reason": reason,
            "p_approval_password": approval_password,
        }
        if void_date:
            payload["p_void_date"] = void_date
        return self._rpc("void_sale", payload)