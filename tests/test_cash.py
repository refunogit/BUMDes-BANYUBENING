from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from app.auth.models import Session
from app.cash import CashService


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "record_cash_transaction":
            return {
                "status": "OK",
                "transaction_id": str(UUID(int=1)),
                "debit_account": payload["p_to_account_code"],
                "credit_account": payload["p_from_account_code"],
            }
        if name == "record_gopay_topup":
            return {"status": "OK", "transaction_id": str(UUID(int=2))}
        if name == "record_gopay_reconciliation":
            return {"status": "OK", "difference": "500"}
        if name == "get_account_balance":
            return {"account_code": payload["p_account_code"], "balance": "100000"}
        return {"status": "OK"}


def make_service() -> tuple[CashService, FakeGateway]:
    gateway = FakeGateway()
    session = Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=3),
        email="kasir@example.test",
    )
    return CashService(gateway, session=session, device_id=UUID(int=4)), gateway  # type: ignore[arg-type]


def test_manual_expense_payload_is_idempotent_and_categorized() -> None:
    service, gateway = make_service()
    request_id = UUID(int=5)

    result = service.record_transaction(
        transaction_type="EXPENSE",
        amount=Decimal("25000"),
        from_account_code="1-100",
        to_account_code="5-303",
        category="Konsumsi",
        description="Konsumsi rapat",
        transaction_at="2026-12-17T12:00:00+07:00",
        reason="Rapat pengurus",
        client_request_id=request_id,
    )

    assert result["debit_account"] == "5-303"
    payload = gateway.calls[0][1]
    assert payload["p_client_request_id"] == str(request_id)
    assert payload["p_category"] == "Konsumsi"
    assert payload["p_reason"] == "Rapat pengurus"


def test_gopay_topup_defaults_admin_and_reconciles() -> None:
    service, gateway = make_service()

    assert service.topup_gopay(
        amount=Decimal("100000"),
        transaction_at="2026-12-17T13:00:00+07:00",
    )["status"] == "OK"
    assert service.reconcile_gopay(
        statement_start="2026-12-01",
        statement_end="2026-12-17",
        statement_balance=Decimal("100500"),
        reason="Selisih manual",
    )["difference"] == "500"
    assert service.get_account_balance("1-101", as_of="2026-12-17")["balance"] == "100000"

    topup_payload = gateway.calls[0][1]
    assert topup_payload["p_admin"] == "1500"
    assert topup_payload["p_source_account_code"] == "1-100"
    recon_payload = gateway.calls[1][1]
    assert recon_payload["p_reason"] == "Selisih manual"