"""COA dan kalkulasi saldo awal berbasis Decimal."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Iterable


class AccountType(str, Enum):
    ASSET = "ASSET"
    LIABILITY = "LIABILITY"
    EQUITY = "EQUITY"
    REVENUE = "REVENUE"
    EXPENSE = "EXPENSE"


class NormalBalance(str, Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


@dataclass(frozen=True, slots=True)
class Account:
    code: str
    name: str
    account_type: AccountType
    normal_balance: NormalBalance

    @property
    def is_asset(self) -> bool:
        return self.account_type is AccountType.ASSET


DEFAULT_COA: tuple[Account, ...] = (
    Account("1-100", "Kas Tunai", AccountType.ASSET, NormalBalance.DEBIT),
    Account("1-101", "Saldo GoPay tunggal", AccountType.ASSET, NormalBalance.DEBIT),
    Account("1-105", "Bank", AccountType.ASSET, NormalBalance.DEBIT),
    Account("1-110", "Piutang", AccountType.ASSET, NormalBalance.DEBIT),
    Account("1-130", "Dibayar di Muka", AccountType.ASSET, NormalBalance.DEBIT),
    Account("1-200", "Persediaan", AccountType.ASSET, NormalBalance.DEBIT),
    Account("1-210", "Tanah/Bangunan", AccountType.ASSET, NormalBalance.DEBIT),
    Account("1-220", "Aset Tetap Lain", AccountType.ASSET, NormalBalance.DEBIT),
    Account("1-290", "Akumulasi Penyusutan", AccountType.ASSET, NormalBalance.CREDIT),
    Account("2-101", "Hutang Lancar", AccountType.LIABILITY, NormalBalance.CREDIT),
    Account("2-201", "Utang PADes", AccountType.LIABILITY, NormalBalance.CREDIT),
    Account("2-202", "Utang Pajak", AccountType.LIABILITY, NormalBalance.CREDIT),
    Account("2-301", "Hutang Jangka Panjang", AccountType.LIABILITY, NormalBalance.CREDIT),
    Account("3-101", "Modal Disetor", AccountType.EQUITY, NormalBalance.CREDIT),
    Account("3-200", "Penarikan Modal/Distribusi Laba", AccountType.EQUITY, NormalBalance.DEBIT),
    Account("3-300", "Laba Ditahan", AccountType.EQUITY, NormalBalance.CREDIT),
    Account("3-900", "Ikhtisar Laba Sementara", AccountType.EQUITY, NormalBalance.CREDIT),
    Account("4-101", "Pendapatan Unit ATK", AccountType.REVENUE, NormalBalance.CREDIT),
    Account("4-102", "Pendapatan Unit Fotocopy/Print", AccountType.REVENUE, NormalBalance.CREDIT),
    Account("4-103", "Pendapatan Unit Banner", AccountType.REVENUE, NormalBalance.CREDIT),
    Account("4-201", "Pendapatan Jasa PLN", AccountType.REVENUE, NormalBalance.CREDIT),
    Account("4-202", "Margin Token Listrik", AccountType.REVENUE, NormalBalance.CREDIT),
    Account("4-203", "Margin Pulsa", AccountType.REVENUE, NormalBalance.CREDIT),
    Account("4-204", "Margin Paket Data", AccountType.REVENUE, NormalBalance.CREDIT),
    Account("4-205", "Margin E-Wallet", AccountType.REVENUE, NormalBalance.CREDIT),
    Account("4-900", "Pendapatan Lain-lain", AccountType.REVENUE, NormalBalance.CREDIT),
    Account("5-100", "HPP", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-200", "Kerugian Persediaan", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-301", "Beban Gaji", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-302", "Beban ATK", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-303", "Beban Konsumsi", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-304", "Beban Transport", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-305", "Beban Listrik/Air Sendiri", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-306", "Beban Internet", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-307", "Beban Sewa", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-308", "Beban Perawatan", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-309", "Beban Penyusutan", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-310", "Beban Perlengkapan", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-311", "Admin Bank/Top-up", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-601", "Beban Pajak", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-701", "Beban Bagi Hasil", AccountType.EXPENSE, NormalBalance.DEBIT),
    Account("5-900", "Beban Lain-lain", AccountType.EXPENSE, NormalBalance.DEBIT),
)

DEFAULT_COA_BY_CODE = {account.code: account for account in DEFAULT_COA}


def normal_balance_for(account_type: AccountType, code: str = "") -> NormalBalance:
    if code == "1-290":
        return NormalBalance.CREDIT
    if code == "3-200":
        return NormalBalance.DEBIT
    if account_type in {AccountType.ASSET, AccountType.EXPENSE}:
        return NormalBalance.DEBIT
    return NormalBalance.CREDIT


def as_decimal(value: Decimal | int | float | str) -> Decimal:
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Nilai uang tidak valid: {value!r}") from exc
    if not result.is_finite():
        raise ValueError("Nilai uang harus finite.")
    return result.quantize(Decimal("0.01"))


@dataclass(frozen=True, slots=True)
class OpeningBalanceLine:
    account: Account
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    subledger_type: str = "NONE"
    subledger_reference: str | None = None
    import_key: str | None = None
    description: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.account.is_asset:
            raise ValueError("Saldo awal wizard hanya menerima akun aset.")
        if self.debit < 0 or self.credit < 0:
            raise ValueError("Debit/kredit tidak boleh negatif.")
        if not ((self.debit > 0 and self.credit == 0) or (self.credit > 0 and self.debit == 0)):
            raise ValueError("Setiap baris saldo awal harus debit atau kredit, bukan keduanya.")
        if self.subledger_type not in {
            "NONE", "CASH", "GOPAY", "BANK", "RECEIVABLE", "INVENTORY", "FIXED_ASSET"
        }:
            raise ValueError("Tipe subledger tidak dikenal.")

    def to_payload(self) -> dict[str, Any]:
        return {
            "account_code": self.account.code,
            "debit": f"{self.debit:.2f}",
            "credit": f"{self.credit:.2f}",
            "subledger_type": self.subledger_type,
            "subledger_reference": self.subledger_reference,
            "import_key": self.import_key,
            "description": self.description,
            "metadata": self.metadata,
        }


@dataclass(slots=True)
class OpeningBalanceCalculator:
    lines: list[OpeningBalanceLine] = field(default_factory=list)

    def add(self, line: OpeningBalanceLine) -> None:
        if line.import_key and any(existing.import_key == line.import_key for existing in self.lines):
            raise ValueError(f"Kunci impor duplikat: {line.import_key}")
        self.lines.append(line)

    def extend(self, lines: Iterable[OpeningBalanceLine]) -> None:
        for line in lines:
            self.add(line)

    @property
    def total_debit(self) -> Decimal:
        return sum((line.debit for line in self.lines), Decimal("0.00"))

    @property
    def total_credit(self) -> Decimal:
        return sum((line.credit for line in self.lines), Decimal("0.00"))

    @property
    def modal_credit(self) -> Decimal:
        return self.total_debit - self.total_credit

    @property
    def balanced(self) -> bool:
        return (
            bool(self.lines)
            and self.total_debit > 0
            and self.modal_credit >= 0
            and self.total_debit == self.total_credit + self.modal_credit
        )

    def validate(self) -> None:
        if not self.lines:
            raise ValueError("Saldo awal minimal memiliki satu baris.")
        if self.total_debit <= 0:
            raise ValueError("Total debit saldo awal harus lebih dari nol.")
        if self.modal_credit < 0:
            raise ValueError("Kredit aset tidak boleh melebihi debit; modal menjadi negatif.")

    def to_payload(self) -> list[dict[str, Any]]:
        self.validate()
        return [line.to_payload() for line in self.lines]
