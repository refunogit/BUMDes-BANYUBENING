"""Layanan kas manual, GoPay, dan rekonsiliasi online."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class CashError(RuntimeError):
    """Transaksi kas ditolak server."""


class CashService:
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
            raise CashError(f"Server kas menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise CashError(f"Respons {name} tidak valid.")
        return result

    def record_transaction(
        self,
        *,
        transaction_type: str,
        amount: Decimal | int | str,
        from_account_code: str,
        to_account_code: str,
        category: str,
        description: str,
        transaction_at: str,
        reason: str | None = None,
        reference: str | None = None,
        client_request_id: UUID | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "record_cash_transaction",
            {
                "p_transaction_type": transaction_type,
                "p_amount": str(amount),
                "p_from_account_code": from_account_code,
                "p_to_account_code": to_account_code,
                "p_category": category,
                "p_description": description,
                "p_transaction_at": transaction_at,
                "p_reason": reason,
                "p_reference": reference,
                "p_client_request_id": str(client_request_id or uuid4()),
            },
        )

    def topup_gopay(
        self,
        *,
        amount: Decimal | int | str,
        admin: Decimal | int | str = Decimal("1500"),
        source_account_code: str = "1-100",
        transaction_at: str,
        note: str | None = None,
        client_request_id: UUID | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "record_gopay_topup",
            {
                "p_amount": str(amount),
                "p_admin": str(admin),
                "p_source_account_code": source_account_code,
                "p_transaction_at": transaction_at,
                "p_note": note,
                "p_client_request_id": str(client_request_id or uuid4()),
            },
        )

    def reconcile_gopay(
        self,
        *,
        statement_start: str,
        statement_end: str,
        statement_balance: Decimal | int | str,
        reason: str,
        client_request_id: UUID | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "record_gopay_reconciliation",
            {
                "p_statement_start": statement_start,
                "p_statement_end": statement_end,
                "p_statement_balance": str(statement_balance),
                "p_reason": reason,
                "p_client_request_id": str(client_request_id or uuid4()),
            },
        )

    def get_account_balance(
        self,
        account_code: str,
        *,
        as_of: str,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "get_account_balance",
            {"p_account_code": account_code, "p_as_of": as_of},
        )