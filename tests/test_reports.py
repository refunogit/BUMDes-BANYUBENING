from __future__ import annotations

import hashlib
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import httpx
from openpyxl import load_workbook
from pypdf import PdfReader

from app.auth.models import Session
from app.drive import DriveClient
from app.reports import (
    ReportRow,
    ReportService,
    generate_excel_report,
    generate_financial_report_pdf,
)


def sample_bundle() -> dict:
    return {
        "trial_balance": {
            "rows": [
                {"code": "1-100", "name": "Kas Tunai", "opening_balance": 1000, "debit": 500, "credit": 200, "closing_balance": 1300, "closing_debit": 1300, "closing_credit": 0},
                {"code": "1-290", "name": "Akumulasi Penyusutan", "opening_balance": 100, "debit": 0, "credit": 50, "closing_balance": 150, "closing_debit": 0, "closing_credit": 150},
                {"code": "3-101", "name": "Modal Disetor", "opening_balance": 1000, "debit": 0, "credit": 0, "closing_balance": 1000, "closing_debit": 0, "closing_credit": 1000},
                {"code": "4-101", "name": "Pendapatan Unit ATK", "opening_balance": 0, "debit": 0, "credit": 3000, "closing_balance": 3000, "closing_debit": 0, "closing_credit": 3000},
                {"code": "5-303", "name": "Beban Konsumsi", "opening_balance": 0, "debit": 25000, "credit": 0, "closing_balance": 25000, "closing_debit": 25000, "closing_credit": 0},
            ],
            "totals": {"balanced": True},
        },
        "balance_sheet": {
            "assets": [
                {"code": "1-100", "name": "Kas Tunai", "normal_balance": "DEBIT", "amount": 1300},
                {"code": "1-290", "name": "Akumulasi Penyusutan", "normal_balance": "CREDIT", "amount": -150},
            ],
            "liabilities": [],
            "equity": [
                {"code": "3-101", "name": "Modal Disetor", "normal_balance": "CREDIT", "amount": 1000}
            ],
            "current_earnings": 0,
        },
        "income_statement": {
            "revenue": [{"code": "4-101", "name": "Pendapatan Unit ATK", "amount": 3000}],
            "expense": [{"code": "5-303", "name": "Beban Konsumsi", "amount": 25000}],
        },
        "cash_flow": {
            "opening_cash": 1000,
            "categories": [{"category": "OPERASI", "net_cash_flow": 300}],
            "closing_cash": 1300,
        },
        "equity_changes": {
            "rows": [{"code": "3-101", "name": "Modal Disetor", "movement": 0}],
            "net_income": -22000,
        },
        "monthly_recap": {
            "rows": [{"date": "2026-12-17", "transaction_count": 2, "subtotal": 10000, "discount": 500, "total": 9500, "hpp": 4000, "gross_margin": 5500}]
        },
        "coa": {
            "rows": [{"code": "1-100", "name": "Kas Tunai", "account_type": "ASSET", "normal_balance": "DEBIT", "is_system": True, "is_active": True}]
        },
        "catalog": {
            "rows": [{"code": "ATK-001", "name": "Pensil 2B", "category": "ATK", "unit": "pcs", "hpp": 1000, "price": 3000, "stock": 12, "minimum_stock": 2, "barcode": "123"}]
        },
        "journal": {
            "rows": [{"journal_date": "2026-12-17", "journal_no": "NT-001", "source_type": "SALE", "account_code": "1-100", "line_description": "Penjualan", "debit": 5000, "credit": 0}]
        },
    }


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "get_trial_balance":
            return {"report_type": "TRIAL_BALANCE", "rows": [], "totals": {"balanced": True}}
        if name == "get_balance_sheet":
            return {"report_type": "BALANCE_SHEET", "balanced": True}
        if name == "get_income_statement":
            return {"report_type": "INCOME_STATEMENT", "net_income": 0}
        if name == "get_cash_flow":
            return {"report_type": "CASH_FLOW", "closing_cash": 0}
        if name == "get_equity_changes":
            return {"report_type": "EQUITY_CHANGES", "rows": []}
        if name == "get_journal_book":
            return {"report_type": "LEDGER" if payload.get("p_account_code") else "JOURNAL", "rows": []}
        if name == "get_monthly_recap":
            return {"report_type": "MONTHLY_RECAP", "rows": []}
        if name == "get_coa_report":
            return {"report_type": "COA", "rows": []}
        if name == "get_catalog_report":
            return {"report_type": "CATALOG", "rows": []}
        if name == "register_drive_file":
            return {"status": "OK", "id": str(UUID(int=1))}
        return {}


def test_report_service_builds_all_eight_plus_journal() -> None:
    gateway = FakeGateway()
    session = Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=2),
        email="kasir@example.test",
    )
    service = ReportService(gateway, session=session, device_id=UUID(int=3))  # type: ignore[arg-type]

    bundle = service.build_bundle(start="2026-01-01", end="2026-12-31")

    assert set(bundle) == {
        "trial_balance",
        "balance_sheet",
        "income_statement",
        "cash_flow",
        "equity_changes",
        "monthly_recap",
        "coa",
        "catalog",
        "journal",
    }
    assert bundle["trial_balance"]["totals"]["balanced"] is True
    assert service.ledger(start="2026-01-01", end="2026-12-31", account_code="1-100")["report_type"] == "LEDGER"


def test_excel_has_live_formulas_protection_freeze_and_currency(tmp_path: Path) -> None:
    output = tmp_path / "laporan.xlsx"
    generate_excel_report(sample_bundle(), output, period_label="Tahun 2026")
    workbook = load_workbook(output, data_only=False)

    assert {"Neraca Saldo", "Laba Rugi", "Neraca", "Arus Kas", "Perubahan Ekuitas", "Rekap Transaksi", "COA", "Katalog Barang", "Jurnal & Buku Besar"}.issubset(workbook.sheetnames)
    trial = workbook["Neraca Saldo"]
    income = workbook["Laba Rugi"]
    balance = workbook["Neraca"]
    assert trial.freeze_panes == "A6"
    assert trial.protection.sheet is True
    assert trial["A5"].protection.locked is True
    assert trial["A6"].protection.locked is False
    assert trial["C6"].number_format == "#.##0"
    assert any(isinstance(cell.value, str) and "='Neraca Saldo'!" in cell.value for row in income.iter_rows() for cell in row)
    assert any(isinstance(cell.value, str) and "='Laba Rugi'!" in cell.value for row in balance.iter_rows() for cell in row)


def test_financial_report_pdf_has_header_and_selectable_text(tmp_path: Path) -> None:
    output = tmp_path / "neraca.pdf"
    generate_financial_report_pdf(
        output,
        company_name="BUMDes Banyu Bening",
        report_title="Neraca",
        period_label="Per 31 Desember 2026",
        rows=[
            ReportRow("ASET", bold=True),
            ReportRow("Kas dan setara kas", "1-100", Decimal("1000000"), indent=1),
            ReportRow("JUMLAH ASET", "", Decimal("1000000"), bold=True),
        ],
        signature_place="Banyu Bening",
        signature_date=date(2026, 12, 31),
        cashier_name="Kasir Utama",
        chairperson_name="Ketua BUMDes",
        dot_leader=True,
    )
    reader = PdfReader(output)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)

    assert output.read_bytes().startswith(b"%PDF")
    assert "BUMDes Banyu Bening" in text
    assert "NERACA" in text
    assert "Kas dan setara kas" in text
    assert "1.000.000" in text
    assert len(reader.outline) >= 1


def test_drive_upload_verify_and_permanent_delete(tmp_path: Path) -> None:
    source = tmp_path / "laporan.pdf"
    source.write_bytes(b"%PDF-test-content")
    md5 = hashlib.md5(source.read_bytes()).hexdigest()
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url)))
        if request.method == "POST" and "upload" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "id": "drive-file-1",
                    "name": "laporan.pdf",
                    "mimeType": "application/pdf",
                    "size": str(source.stat().st_size),
                    "md5Checksum": md5,
                },
            )
        if request.method == "GET" and request.url.path.endswith("/drive-file-1"):
            return httpx.Response(
                200,
                json={
                    "id": "drive-file-1",
                    "size": str(source.stat().st_size),
                    "md5Checksum": md5,
                    "trashed": False,
                },
            )
        if request.method == "DELETE":
            return httpx.Response(204)
        return httpx.Response(404, json={"error": "not found"})

    client = DriveClient("token", transport=httpx.MockTransport(handler))
    uploaded = client.upload_file(
        source,
        folder_id="folder-1",
        fiscal_year=2026,
        category="LAPORAN",
        permanent=False,
    )

    assert uploaded.file_id == "drive-file-1"
    assert uploaded.verified is True
    assert uploaded.checksum == md5
    assert client.verify_file("drive-file-1", source) is True
    client.delete_permanent("drive-file-1")
    assert any(method == "DELETE" for method, _ in calls)


def sample_lpj_bundle() -> dict:
    months = []
    tax_rows = []
    for month in range(1, 13):
        start = f"2026-{month:02d}-01"
        end = f"2026-{month:02d}-28"
        months.append(
            {
                "month": month,
                "period_start": start,
                "period_end": end,
                "income_statement": {
                    "revenue": [{"code": "4-101", "name": "Pendapatan Unit ATK", "amount": 1000000}],
                    "expense": [{"code": "5-303", "name": "Beban Konsumsi", "amount": 200000}],
                    "total_revenue": 1000000,
                    "total_expense": 201000,
                    "net_income": 799000,
                    "omzet": 1000000,
                    "tax": 1000,
                },
                "balance_sheet": {
                    "assets": [{"code": "1-100", "name": "Kas Tunai", "amount": 2000000}],
                    "liabilities": [{"code": "2-201", "name": "Hutang PADes", "amount": 100000}],
                    "equity": [{"code": "3-101", "name": "Modal Disetor", "amount": 1100000}],
                    "current_earnings": 800000,
                    "total_assets": 2000000,
                    "total_liabilities": 100000,
                    "total_equity": 1900000,
                    "total_liabilities_equity": 2000000,
                    "balanced": True,
                },
            }
        )
        tax_rows.append(
            {
                "month": month,
                "omzet_tax": 1000000,
                "tax_rate": 0.005,
                "tax_amount": 5000,
                "tax_status": "ACCRUED",
                "omzet_pades": 1000000,
                "pades_rate": 0.01,
                "pades_amount": 10000,
                "pades_status": "ACCRUED",
            }
        )
    return {
        "report_type": "LPJ",
        "year": 2026,
        "page_count": 28,
        "months": months,
        "tax_pades": {
            "rows": tax_rows,
            "totals": {"tax_amount": 60000, "pades_amount": 120000},
        },
        "annual_income_statement": months[0]["income_statement"],
        "annual_balance_sheet": months[0]["balance_sheet"],
    }


def test_lpj_pdf_is_exactly_28_pages_without_cover(tmp_path: Path) -> None:
    from app.reports.lpj import LPJProfile, generate_lpj_pdf

    output = tmp_path / "lpj-2026.pdf"
    generate_lpj_pdf(
        output,
        bundle=sample_lpj_bundle(),
        profile=LPJProfile(
            signature_place="Banyu Bening",
            signature_date=date(2027, 1, 1),
            cashier_name="Kasir Utama",
            chairperson_name="Ketua BUMDes",
        ),
    )
    reader = PdfReader(output)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)

    assert len(reader.pages) == 28
    assert len(reader.outline) == 28
    assert "LPJ TAHUN 2026" in text
    assert "LABA RUGI JANUARI" in text
    assert "NERACA DESEMBER" in text
    assert "REKAP PAJAK" in text
    assert "REKAP BAGI HASIL" in text
    assert "LABA RUGI TAHUNAN" in text
    assert "NERACA TAHUNAN" in text
    assert "Halaman 28/28" in text
    assert "Kasir Utama" in text
    assert "Ketua BUMDes" in text


def test_lpj_service_loads_generates_and_registers_drive(tmp_path: Path) -> None:
    from app.reports.lpj import LPJProfile
    from app.reports.lpj_service import LPJService

    class LPJGateway(FakeGateway):
        def rpc(self, name, payload=None, *, context=None):
            self.calls.append((name, dict(payload or {})))
            if name == "get_lpj_bundle":
                return sample_lpj_bundle()
            return super().rpc(name, payload, context=context)

    gateway = LPJGateway()
    session = Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=9),
        email="kasir@example.test",
    )
    service = LPJService(gateway, session=session, device_id=UUID(int=10))  # type: ignore[arg-type]
    output = service.generate(
        year=2026,
        output_path=tmp_path / "lpj-service.pdf",
        profile=LPJProfile(),
    )
    assert len(PdfReader(output).pages) == 28

    source = output
    md5 = hashlib.md5(source.read_bytes()).hexdigest()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and "upload" in str(request.url):
            body = request.content.decode("utf-8", errors="ignore")
            assert '"documentType":"LPJ"' in body
            assert '"pages":"28"' in body
            return httpx.Response(
                200,
                json={
                    "id": "lpj-drive-1",
                    "name": source.name,
                    "mimeType": "application/pdf",
                    "size": str(source.stat().st_size),
                    "md5Checksum": md5,
                },
            )
        return httpx.Response(404, json={"error": "not found"})

    drive = DriveClient("token", transport=httpx.MockTransport(handler))
    uploaded = service.upload(
        drive_client=drive,
        path=output,
        year=2026,
        folder_id="folder-lpj",
    )
    assert uploaded.verified is True
    assert ("register_drive_file", {
        "p_drive_file_id": "lpj-drive-1",
        "p_fiscal_year": 2026,
        "p_category": "LAPORAN",
        "p_file_name": source.name,
        "p_mime_type": "application/pdf",
        "p_size_bytes": source.stat().st_size,
        "p_checksum": md5,
        "p_is_permanent": False,
        "p_metadata": {"document_type": "LPJ", "pages": 28, "year": 2026},
        "p_verified": True,
    }) in gateway.calls
