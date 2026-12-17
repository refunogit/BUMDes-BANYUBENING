"""Layanan pajak bulanan dan bagi hasil PADes."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class TaxPadesError(RuntimeError):
    """Server menolak perhitungan atau pembayaran."""


class TaxPadesService:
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
            raise TaxPadesError(f"Server pajak/bagi hasil menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise TaxPadesError(f"Respons {name} tidak valid.")
        return result

    def calculate_tax(self, *, year: int, month: int) -> Mapping[str, Any]:
        return self._rpc(
            "calculate_monthly_tax",
            {"p_year": year, "p_month": month},
        )

    def pay_tax(
        self,
        *,
        year: int,
        month: int,
        amount: int | float,
        account_code: str,
        paid_at: str,
        reported_at: str,
        bpe_ntpn: str,
        evidence_drive_file_id: UUID | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "pay_monthly_tax",
            {
                "p_year": year,
                "p_month": month,
                "p_amount": amount,
                "p_account_code": account_code,
                "p_paid_at": paid_at,
                "p_reported_at": reported_at,
                "p_bpe_ntpn": bpe_ntpn,
                "p_evidence_drive_file_id": (
                    str(evidence_drive_file_id) if evidence_drive_file_id else None
                ),
            },
        )

    def calculate_pades(
        self,
        *,
        year: int,
        month: int,
        manual_rate: float | None = None,
        approval_password: str | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "calculate_pades",
            {
                "p_year": year,
                "p_month": month,
                "p_manual_rate": manual_rate,
                "p_approval_password": approval_password,
            },
        )

    def pay_pades(
        self,
        *,
        year: int,
        month: int,
        amount: int | float,
        account_code: str,
        paid_at: str,
        note: str | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "pay_pades",
            {
                "p_year": year,
                "p_month": month,
                "p_amount": amount,
                "p_account_code": account_code,
                "p_paid_at": paid_at,
                "p_note": note,
            },
        )

    def recap(self, *, year: int) -> Mapping[str, Any]:
        return self._rpc("get_tax_pades_recap", {"p_year": year})