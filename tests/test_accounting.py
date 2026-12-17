from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import re
from uuid import UUID

import pytest

from app.accounting.models import (
    DEFAULT_COA,
    DEFAULT_COA_BY_CODE,
    Account,
    AccountType,
    NormalBalance,
    OpeningBalanceCalculator,
    OpeningBalanceLine,
    normal_balance_for,
)
from app.auth.models import Session
from app.onboarding.service import OnboardingService


def test_default_coa_matches_server_migration_exactly() -> None:
    migration = (
        Path(__file__).resolve().parents[1]
        / "supabase"
        / "migrations"
        / "20261217000500_p4_onboarding_coa.sql"
    ).read_text()
    rows = re.findall(
        r"\('([1-5]-[0-9]{3})', '([^']+)', '(ASSET|LIABILITY|EQUITY|REVENUE|EXPENSE)', '(DEBIT|CREDIT)'\)",
        migration,
    )
    server_accounts = {
        code: (name, account_type, normal_balance)
        for code, name, account_type, normal_balance in rows
    }
    client_accounts = {
        account.code: (
            account.name,
            account.account_type.value,
            account.normal_balance.value,
        )
        for account in DEFAULT_COA
    }

    assert len(DEFAULT_COA) == 42
    assert client_accounts == server_accounts


def test_normal_balance_rules_for_contra_and_new_accounts() -> None:
    assert normal_balance_for(AccountType.ASSET) is NormalBalance.DEBIT
    assert normal_balance_for(AccountType.EXPENSE) is NormalBalance.DEBIT
    assert normal_balance_for(AccountType.LIABILITY) is NormalBalance.CREDIT
    assert normal_balance_for(AccountType.EQUITY) is NormalBalance.CREDIT
    assert normal_balance_for(AccountType.REVENUE) is NormalBalance.CREDIT
    assert normal_balance_for(AccountType.ASSET, "1-290") is NormalBalance.CREDIT
    assert normal_balance_for(AccountType.EQUITY, "3-200") is NormalBalance.DEBIT


def test_opening_balance_modal_credit_and_payload() -> None:
    calculator = OpeningBalanceCalculator()
    calculator.add(
        OpeningBalanceLine(
            account=DEFAULT_COA_BY_CODE["1-100"],
            debit=Decimal("1000000"),
            import_key="cash-1",
        )
    )
    calculator.add(
        OpeningBalanceLine(
            account=DEFAULT_COA_BY_CODE["1-200"],
            debit=Decimal("500000"),
            subledger_type="INVENTORY",
            import_key="stock-1",
            metadata={"product_id": str(UUID(int=1)), "quantity": 10, "unit_cost": 50000},
        )
    )

    assert calculator.total_debit == Decimal("1500000")
    assert calculator.total_credit == Decimal("0")
    assert calculator.modal_credit == Decimal("1500000")
    assert calculator.balanced is True
    payload = calculator.to_payload()
    assert payload[0]["account_code"] == "1-100"
    assert payload[0]["debit"] == "1000000.00"


def test_opening_balance_rejects_non_asset_and_duplicate_import_key() -> None:
    with pytest.raises(ValueError, match="hanya menerima akun aset"):
        OpeningBalanceLine(
            account=DEFAULT_COA_BY_CODE["3-101"],
            credit=Decimal("1000"),
        )

    calculator = OpeningBalanceCalculator()
    line = OpeningBalanceLine(
        account=DEFAULT_COA_BY_CODE["1-100"],
        debit=Decimal("1000"),
        import_key="sama",
    )
    calculator.add(line)
    with pytest.raises(ValueError, match="duplikat"):
        calculator.add(line)


def test_opening_balance_rejects_negative_modal() -> None:
    calculator = OpeningBalanceCalculator(
        lines=[
            OpeningBalanceLine(
                account=DEFAULT_COA_BY_CODE["1-100"],
                debit=Decimal("1000"),
            ),
            OpeningBalanceLine(
                account=DEFAULT_COA_BY_CODE["1-290"],
                credit=Decimal("5000"),
            ),
        ]
    )

    with pytest.raises(ValueError, match="melebihi debit"):
        calculator.validate()


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "get_onboarding_status":
            return {"coa_ready": True, "ready": False}
        if name == "create_opening_balance_batch":
            return {"status": "DRAFT", "batch_id": str(UUID(int=2))}
        if name == "post_opening_balance_batch":
            return {"status": "POSTED", "modal_credit": 1000}
        if name == "set_training_mode":
            return {"status": "OK", "training_mode": payload["p_enabled"]}
        return {"status": "OK"}


def test_onboarding_service_uses_rpc_and_calculator_payload() -> None:
    gateway = FakeGateway()
    service = OnboardingService(
        gateway,  # type: ignore[arg-type]
        session=Session(
            access_token="token",
            refresh_token="refresh",
            expires_at=9999999999,
            user_id=UUID(int=1),
            email="kasir@example.test",
        ),
        device_id=UUID(int=3),
    )
    calculator = OpeningBalanceCalculator(
        lines=[
            OpeningBalanceLine(
                account=DEFAULT_COA_BY_CODE["1-100"],
                debit=Decimal("1000"),
            )
        ]
    )

    assert service.get_status()["coa_ready"] is True
    created = service.create_opening_balance(calculator, batch_no="OPEN-001")
    assert created["status"] == "DRAFT"
    assert service.post_opening_balance(UUID(int=2))["status"] == "POSTED"
    assert service.set_training_mode(True)["training_mode"] is True

    create_call = next(payload for name, payload in gateway.calls if name == "create_opening_balance_batch")
    assert create_call["p_batch_no"] == "OPEN-001"
    assert create_call["p_items"][0]["account_code"] == "1-100"
