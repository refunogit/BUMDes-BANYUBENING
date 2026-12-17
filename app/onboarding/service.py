"""Layanan onboarding dan saldo awal melalui prosedur server."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from app.accounting.models import OpeningBalanceCalculator
from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class OnboardingError(RuntimeError):
    """Langkah onboarding belum dapat diselesaikan."""


class OnboardingService:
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
            raise OnboardingError(f"Server onboarding tidak dapat memproses {name}.") from exc
        if not isinstance(result, Mapping):
            raise OnboardingError(f"Respons {name} tidak valid.")
        return result

    def get_status(self) -> Mapping[str, Any]:
        return self._rpc("get_onboarding_status")

    def create_opening_balance(
        self,
        calculator: OpeningBalanceCalculator,
        *,
        batch_no: str | None = None,
    ) -> Mapping[str, Any]:
        payload = {"p_items": calculator.to_payload()}
        if batch_no:
            payload["p_batch_no"] = batch_no
        return self._rpc("create_opening_balance_batch", payload)

    def post_opening_balance(
        self,
        batch_id: UUID,
        *,
        opening_date: str = "2026-12-17",
    ) -> Mapping[str, Any]:
        return self._rpc(
            "post_opening_balance_batch",
            {"p_batch_id": str(batch_id), "p_opening_date": opening_date},
        )

    def set_training_mode(self, enabled: bool) -> Mapping[str, Any]:
        return self._rpc("set_training_mode", {"p_enabled": enabled})
