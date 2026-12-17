from __future__ import annotations

from decimal import Decimal
from uuid import UUID

import pytest

from app.accounting.journal import JournalService
from app.auth.models import Session
from app.pos.calculator import (
    discount_amount,
    evaluate_expression,
    margin_amount,
    margin_ratio,
    money,
)
from app.pos.service import PosService


def test_calculator_safe_arithmetic_and_money_rounding() -> None:
    assert evaluate_expression("2 + 3 * 4") == Decimal("14.00")
    assert evaluate_expression("(10 - 4) / 2") == Decimal("3.00")
    assert money("1000.005") == Decimal("1000.01")
    with pytest.raises(ValueError, match="tidak diizinkan|tidak valid"):
        evaluate_expression("__import__('os').system('ls')")
    with pytest.raises(ValueError, match="nol"):
        evaluate_expression("10 / 0")


def test_manual_discount_nominal_and_percent() -> None:
    assert discount_amount(67000, "PERCENT", 10) == Decimal("6700.00")
    assert discount_amount(67000, "NOMINAL", 500) == Decimal("500.00")
    with pytest.raises(ValueError, match="melebihi 100"):
        discount_amount(1000, "PERCENT", 101)
    with pytest.raises(ValueError, match="melebihi nilai"):
        discount_amount(1000, "NOMINAL", 1500)


def test_margin_uses_price_and_hpp_snapshot() -> None:
    assert margin_amount(67000, "57932") == Decimal("9068.00")
    assert margin_ratio(67000, "57932") == Decimal("13.53")
    assert margin_ratio(0, 0) == Decimal("0.00")


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "complete_sale":
            return {"status": "OK", "sale_id": payload["p_sale"]["sale_id"]}
        if name == "create_held_cart":
            return {"status": "OK", "hold_no": "HOLD-TEST-0001"}
        if name == "delete_held_cart":
            return {"status": "OK"}
        if name == "void_sale":
            return {"status": "OK", "sale_id": payload["p_sale_id"]}
        if name == "add_coa_account":
            return {"status": "OK", "code": payload["p_code"]}
        if name == "post_journal_entry":
            return {"status": "OK", "journal_id": str(UUID(int=9))}
        if name == "reverse_journal":
            return {"status": "OK", "journal_id": str(UUID(int=10))}
        return {"status": "OK"}


def make_session() -> Session:
    return Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=1),
        email="kasir@example.test",
    )


def test_pos_service_sends_idempotent_sale_and_discount() -> None:
    gateway = FakeGateway()
    service = PosService(gateway, session=make_session(), device_id=UUID(int=3))  # type: ignore[arg-type]
    sale_id = UUID(int=4)

    result = service.complete_sale(
        sale_id=sale_id,
        items=[{"product_id": str(UUID(int=5)), "quantity": 2}],
        payments=[{"method": "TUNAI", "amount": "10000"}],
        discount_type="PERCENT",
        discount_value=10,
        discount_reason="Diskon manual",
        customer_name="Pembeli",
        due_date="2027-01-17",
    )

    assert result["status"] == "OK"
    name, payload = gateway.calls[0]
    assert name == "complete_sale"
    assert payload["p_sale"]["sale_id"] == str(sale_id)
    assert payload["p_sale"]["discount"]["type"] == "PERCENT"
    assert payload["p_sale"]["discount"]["reason"] == "Diskon manual"
    assert payload["p_sale"]["due_date"] == "2027-01-17"


def test_pos_service_hold_and_void() -> None:
    gateway = FakeGateway()
    service = PosService(gateway, session=make_session(), device_id=UUID(int=3))  # type: ignore[arg-type]

    assert service.hold_cart({"items": []}, label="A")["status"] == "OK"
    assert service.delete_held_cart(UUID(int=5))["status"] == "OK"
    assert service.void_sale(UUID(int=6), reason="Batal", approval_password="Rahasia123")["status"] == "OK"

    assert [name for name, _ in gateway.calls] == [
        "create_held_cart",
        "delete_held_cart",
        "void_sale",
    ]


def test_journal_service_manual_and_reversal_payload() -> None:
    gateway = FakeGateway()
    service = JournalService(gateway, session=make_session(), device_id=UUID(int=3))  # type: ignore[arg-type]

    assert service.add_account(
        code="5-312",
        name="Beban Parkir",
        account_type="EXPENSE",
        normal_balance="DEBIT",
    )["status"] == "OK"
    assert service.post_manual(
        lines=[{"account_code": "5-312", "debit": 1000}, {"account_code": "1-100", "credit": 1000}],
        description="Parkir",
        entry_date="2026-12-17",
    )["status"] == "OK"
    assert service.reverse(UUID(int=9), reason="Salah akun", entry_date="2026-12-17")["status"] == "OK"

    assert gateway.calls[1][1]["p_lines"][0]["account_code"] == "5-312"
    assert gateway.calls[2][1]["p_reason"] == "Salah akun"