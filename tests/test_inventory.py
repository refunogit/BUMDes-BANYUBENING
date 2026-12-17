from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from app.auth.models import Session
from app.inventory import (
    InventoryService,
    banner_price,
    digital_margin_price,
    pln_postpaid_total,
)


def test_banner_price_uses_area_design_and_grommets() -> None:
    assert banner_price(2, 3, grommet_count=10) == Decimal("255000.00")
    assert banner_price(0, 3) == Decimal("25000.00")


def test_pln_postpaid_matches_verified_prd_example() -> None:
    result = pln_postpaid_total(22240, 1900, 2500)

    assert result["raw_total"] == Decimal("26640.00")
    assert result["rounded_total"] == Decimal("27000.00")
    assert result["revenue"] == Decimal("2860.00")
    assert result["gopay_deduction"] == Decimal("24140.00")


def test_digital_margin_rules() -> None:
    assert digital_margin_price(50000, "PULSA") == {
        "nominal": Decimal("50000.00"),
        "margin": Decimal("2000.00"),
        "total": Decimal("52000.00"),
    }
    assert digital_margin_price(30000, "PAKET_DATA")["total"] == Decimal("30000.00")
    assert digital_margin_price(50000, "EWALLET")["total"] == Decimal("52000.00")


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "record_purchase":
            return {"status": "OK", "purchase_id": payload["p_purchase"]["purchase_id"]}
        if name == "create_opname":
            return {"status": "OK", "opname_id": payload["p_opname"]["opname_id"]}
        if name == "post_opname":
            return {"status": "OK", "opname_id": payload["p_opname_id"]}
        if name == "get_stock_levels":
            return [{"product_id": str(UUID(int=1)), "quantity": "12"}]
        return {"status": "OK"}


def test_inventory_service_purchase_opname_and_stock_payload() -> None:
    gateway = FakeGateway()
    session = Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=2),
        email="kasir@example.test",
    )
    service = InventoryService(gateway, session=session, device_id=UUID(int=3))  # type: ignore[arg-type]
    purchase_id = UUID(int=4)
    opname_id = UUID(int=5)

    assert service.record_purchase(
        items=[{"product_id": str(UUID(int=1)), "quantity": 5, "unit_cost": 2000}],
        purchase_id=purchase_id,
    )["status"] == "OK"
    assert service.create_opname(
        items=[{"product_id": str(UUID(int=1)), "physical_quantity": 12}],
        opname_date="2026-12-17",
        reason="Hitung harian",
        opname_id=opname_id,
    )["status"] == "OK"
    assert service.post_opname(opname_id)["status"] == "OK"
    assert service.get_stock_levels(low_only=True)["items"][0]["quantity"] == "12"

    assert gateway.calls[0][1]["p_purchase"]["purchase_id"] == str(purchase_id)
    assert gateway.calls[1][1]["p_opname"]["opname_id"] == str(opname_id)
    assert gateway.calls[3][1]["p_low_only"] is True