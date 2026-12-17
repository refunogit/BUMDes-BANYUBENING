"""Layanan piutang tersatu dan cicilan online."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class ReceivableError(RuntimeError):
    """Operasi piutang ditolak server."""


class ReceivableService:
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
            raise ReceivableError(f"Server piutang menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise ReceivableError(f"Respons {name} tidak valid.")
        return result

    def record_installment(
        self,
        *,
        receivable_id: UUID,
        amount: Decimal | int | str,
        payment_method: str,
        account_code: str = "1-100",
        paid_at: str,
        reference: str | None = None,
        note: str | None = None,
        client_request_id: UUID | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "record_installment",
            {
                "p_receivable_id": str(receivable_id),
                "p_amount": str(amount),
                "p_payment_method": payment_method,
                "p_account_code": account_code,
                "p_paid_at": paid_at,
                "p_reference": reference,
                "p_note": note,
                "p_client_request_id": str(client_request_id or uuid4()),
            },
        )

    def update_terms(
        self,
        *,
        receivable_id: UUID,
        due_date: str,
        reminder_days: int = 3,
        note: str | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "update_receivable_terms",
            {
                "p_receivable_id": str(receivable_id),
                "p_due_date": due_date,
                "p_reminder_days": reminder_days,
                "p_note": note,
            },
        )

    def create_pemdes_invoice(
        self,
        *,
        invoice_no: str,
        customer_name: str,
        principal: Decimal | int | str,
        invoice_date: str,
        due_date: str,
        description: str | None = None,
        client_request_id: UUID | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "create_pemdes_invoice",
            {
                "p_invoice_no": invoice_no,
                "p_customer_name": customer_name,
                "p_principal": str(principal),
                "p_invoice_date": invoice_date,
                "p_due_date": due_date,
                "p_description": description,
                "p_client_request_id": str(client_request_id or uuid4()),
            },
        )

    def get_overview(self, *, as_of: str) -> Mapping[str, Any]:
        return self._rpc("get_receivables_overview", {"p_as_of": as_of})

    def get_revenue_cards(self, *, start: str, end: str) -> Mapping[str, Any]:
        return self._rpc(
            "get_revenue_cards",
            {"p_start": start, "p_end": end},
        )
