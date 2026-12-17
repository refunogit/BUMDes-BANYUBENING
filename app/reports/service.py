"""Layanan delapan laporan akuntansi online."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class ReportError(RuntimeError):
    """Laporan tidak dapat dibentuk atau diunggah."""


class ReportService:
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
            raise ReportError(f"Server laporan menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise ReportError(f"Respons {name} tidak valid.")
        return result

    def trial_balance(self, *, start: str, end: str) -> Mapping[str, Any]:
        return self._rpc("get_trial_balance", {"p_start": start, "p_end": end})

    def balance_sheet(self, *, as_of: str) -> Mapping[str, Any]:
        return self._rpc("get_balance_sheet", {"p_as_of": as_of})

    def income_statement(self, *, start: str, end: str) -> Mapping[str, Any]:
        return self._rpc("get_income_statement", {"p_start": start, "p_end": end})

    def cash_flow(self, *, start: str, end: str) -> Mapping[str, Any]:
        return self._rpc("get_cash_flow", {"p_start": start, "p_end": end})

    def equity_changes(self, *, start: str, end: str) -> Mapping[str, Any]:
        return self._rpc("get_equity_changes", {"p_start": start, "p_end": end})

    def journal(self, *, start: str, end: str) -> Mapping[str, Any]:
        return self._rpc(
            "get_journal_book",
            {"p_start": start, "p_end": end, "p_account_code": None},
        )

    def ledger(self, *, start: str, end: str, account_code: str) -> Mapping[str, Any]:
        return self._rpc(
            "get_journal_book",
            {"p_start": start, "p_end": end, "p_account_code": account_code},
        )

    def monthly_recap(self, *, start: str, end: str) -> Mapping[str, Any]:
        return self._rpc("get_monthly_recap", {"p_start": start, "p_end": end})

    def coa(self) -> Mapping[str, Any]:
        return self._rpc("get_coa_report")

    def catalog(self) -> Mapping[str, Any]:
        return self._rpc("get_catalog_report")

    def build_bundle(self, *, start: str, end: str) -> dict[str, Mapping[str, Any]]:
        return {
            "trial_balance": self.trial_balance(start=start, end=end),
            "balance_sheet": self.balance_sheet(as_of=end),
            "income_statement": self.income_statement(start=start, end=end),
            "cash_flow": self.cash_flow(start=start, end=end),
            "equity_changes": self.equity_changes(start=start, end=end),
            "monthly_recap": self.monthly_recap(start=start, end=end),
            "coa": self.coa(),
            "catalog": self.catalog(),
            "journal": self.journal(start=start, end=end),
        }

    def register_drive_file(
        self,
        *,
        drive_file_id: str,
        fiscal_year: int,
        category: str,
        file_name: str,
        mime_type: str,
        size_bytes: int,
        checksum: str,
        is_permanent: bool = False,
        metadata: Mapping[str, Any] | None = None,
        verified: bool = False,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "register_drive_file",
            {
                "p_drive_file_id": drive_file_id,
                "p_fiscal_year": fiscal_year,
                "p_category": category,
                "p_file_name": file_name,
                "p_mime_type": mime_type,
                "p_size_bytes": size_bytes,
                "p_checksum": checksum,
                "p_is_permanent": is_permanent,
                "p_metadata": dict(metadata or {}),
                "p_verified": verified,
            },
        )