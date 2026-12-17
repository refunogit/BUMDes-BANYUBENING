from __future__ import annotations

from pathlib import Path

import pglast
import pytest


MIGRATION_DIR = Path(__file__).resolve().parents[1] / "supabase" / "migrations"


def migration_files() -> list[Path]:
    return sorted(MIGRATION_DIR.glob("*.sql"))


@pytest.mark.schema
def test_all_migrations_are_parseable() -> None:
    files = migration_files()
    assert len(files) >= 2
    for path in files:
        statements = pglast.parse_sql(path.read_text())
        assert statements, f"Migration kosong: {path.name}"


@pytest.mark.schema
def test_core_prd_tables_are_present() -> None:
    sql = "\n".join(path.read_text() for path in migration_files())
    expected = {
        "stores": "stores(1)─(1)users",
        "users": "akun tunggal Kasir",
        "devices": "maksimal tiga perangkat",
        "drafts": "Hot Exit",
        "workspace_state": "workspace lintas perangkat",
        "coa_accounts": "COA",
        "journals": "double-entry",
        "journal_lines": "debit dan kredit",
        "products": "katalog",
        "stock_moves": "kartu stok",
        "sales": "penjualan",
        "sale_items": "snapshot HPP",
        "receivables": "piutang/hutang tersatu",
        "installments": "cicilan",
        "cash_transactions": "kas dan beban manual",
        "assets": "aset",
        "payrolls": "payroll",
        "tax_months": "pajak bulanan",
        "pades_months": "bagi hasil",
        "drive_files": "arsip Drive",
        "rotation_runs": "rotasi first-open",
        "year_summaries": "kompaksi",
        "notifications": "Bell Badge",
        "audit_log": "hash-chain",
    }
    for table, purpose in expected.items():
        assert f"create table public.{table}" in sql, f"{purpose}: tabel {table} tidak ditemukan"


@pytest.mark.schema
def test_all_public_tables_enable_rls() -> None:
    foundation = (MIGRATION_DIR / "20261217000100_p1_foundation.sql").read_text()
    rls = (MIGRATION_DIR / "20261217000200_p1_rls.sql").read_text()
    import re

    tables = set(re.findall(r"create table public\.([a-z_]+)", foundation))
    enabled = set(re.findall(r"alter table public\.([a-z_]+) enable row level security", rls))
    assert tables
    assert tables == enabled


@pytest.mark.schema
def test_device_identity_and_security_invariants_are_encoded() -> None:
    rls = (MIGRATION_DIR / "20261217000200_p1_rls.sql").read_text()
    assert "app.current_store_id() = target_store_id" in rls
    assert "d.revoked_at is null" in rls
    assert "x-device-id" in rls
    assert "check (role = 'Kasir')" in (MIGRATION_DIR / "20261217000100_p1_foundation.sql").read_text()
    assert "store_id uuid not null unique references public.stores(id)" in (
        MIGRATION_DIR / "20261217000100_p1_foundation.sql"
    ).read_text()
