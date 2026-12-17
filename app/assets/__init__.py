"""Layanan aset tetap, penyusutan, pelepasan, dan register aset."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class AssetError(RuntimeError):
    """Operasi aset ditolak server."""


class AssetService:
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
            raise AssetError(f"Server aset menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise AssetError(f"Respons {name} tidak valid.")
        return result

    def add(
        self,
        *,
        asset_code: str,
        name: str,
        category: str,
        is_land: bool,
        acquisition_date: str,
        in_service_date: str,
        cost: int | float,
        useful_life_months: int | None,
        asset_account_code: str = "1-220",
        funding_account_code: str = "1-100",
        salvage_value: int | float = 0,
        record_acquisition: bool = True,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "add_asset",
            {
                "p_asset_code": asset_code,
                "p_name": name,
                "p_category": category,
                "p_is_land": is_land,
                "p_acquisition_date": acquisition_date,
                "p_in_service_date": in_service_date,
                "p_cost": cost,
                "p_useful_life_months": useful_life_months,
                "p_asset_account_code": asset_account_code,
                "p_funding_account_code": funding_account_code,
                "p_salvage_value": salvage_value,
                "p_record_acquisition": record_acquisition,
            },
        )

    def depreciate_month(self, *, year: int, month: int) -> Mapping[str, Any]:
        return self._rpc(
            "run_monthly_depreciation",
            {"p_year": year, "p_month": month},
        )

    def depreciate_catch_up(self, *, year: int, month: int) -> Mapping[str, Any]:
        return self._rpc(
            "run_depreciation_catch_up",
            {"p_through_year": year, "p_through_month": month},
        )

    def dispose(
        self,
        *,
        asset_id: UUID,
        disposed_at: str,
        proceeds: int | float,
        account_code: str,
        reason: str,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "dispose_asset",
            {
                "p_asset_id": str(asset_id),
                "p_disposed_at": disposed_at,
                "p_proceeds": proceeds,
                "p_account_code": account_code,
                "p_reason": reason,
            },
        )

    def register(self) -> Mapping[str, Any]:
        return self._rpc("get_asset_register")