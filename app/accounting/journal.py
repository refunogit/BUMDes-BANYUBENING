"""Layanan mesin jurnal online."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class JournalError(RuntimeError):
    """Jurnal ditolak server."""


class JournalService:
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
            raise JournalError(f"Server menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise JournalError(f"Respons {name} tidak valid.")
        return result

    def add_account(
        self,
        *,
        code: str,
        name: str,
        account_type: str,
        normal_balance: str,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "add_coa_account",
            {
                "p_code": code,
                "p_name": name,
                "p_account_type": account_type,
                "p_normal_balance": normal_balance,
            },
        )

    def post_manual(
        self,
        *,
        lines: Sequence[Mapping[str, Any]],
        description: str,
        entry_date: str,
        source_type: str = "MANUAL",
        source_id: UUID | None = None,
        reason: str | None = None,
        journal_no: str | None = None,
    ) -> Mapping[str, Any]:
        payload: dict[str, Any] = {
            "p_lines": list(lines),
            "p_source_type": source_type,
            "p_source_id": str(source_id) if source_id else None,
            "p_description": description,
            "p_entry_date": entry_date,
            "p_reason": reason,
            "p_journal_no": journal_no,
        }
        return self._rpc("post_journal_entry", payload)

    def reverse(
        self,
        journal_id: UUID,
        *,
        reason: str,
        entry_date: str | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "reverse_journal",
            {
                "p_journal_id": str(journal_id),
                "p_reason": reason,
                "p_entry_date": entry_date,
            },
        )