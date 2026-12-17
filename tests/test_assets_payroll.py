from __future__ import annotations

from datetime import date
from pathlib import Path
from uuid import UUID

from openpyxl import load_workbook
from pypdf import PdfReader

from app.assets import AssetService
from app.auth.models import Session
from app.payroll import PayrollService, generate_payroll_slip_pdf
from app.reports import generate_excel_report


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "add_asset":
            return {"status": "OK", "asset_id": str(UUID(int=1))}
        if name == "run_monthly_depreciation":
            return {"status": "OK", "processed_assets": 1, "total_depreciation": 50000}
        if name == "run_depreciation_catch_up":
            return {"status": "OK", "periods": 12, "total_depreciation": 600000}
        if name == "dispose_asset":
            return {"status": "OK", "book_value": 1800000, "gain_loss": 200000}
        if name == "get_asset_register":
            return {
                "report_type": "ASSET_REGISTER",
                "rows": [
                    {
                        "asset_code": "EQ-01",
                        "name": "Komputer Kasir",
                        "category": "Peralatan",
                        "acquisition_date": "2026-01-10",
                        "acquisition_cost": 2400000,
                        "accumulated_depreciation": 600000,
                        "book_value": 1800000,
                        "useful_life_months": 48,
                        "status": "ACTIVE",
                    }
                ],
            }
        if name == "upsert_employee":
            return {"status": "OK", "employee_id": str(UUID(int=2))}
        if name == "create_payroll":
            return {"status": "OK", "payroll_id": str(UUID(int=3)), "net_salary": 575000}
        if name == "pay_payroll":
            return {"status": "OK", "payroll_id": payload["p_payroll_id"], "net_salary": 575000}
        if name == "get_payroll_slip":
            return {
                "payroll_id": payload["p_payroll_id"],
                "employee_code": "EMP-01",
                "employee_name": "Siti Kasir",
                "position": "Kasir",
                "year": 2026,
                "month": 12,
                "base_salary": 500000,
                "allowance": 100000,
                "deduction": 25000,
                "net_salary": 575000,
                "status": "PAID",
            }
        if name == "get_payroll_history":
            return {
                "year": 2026,
                "rows": [
                    {
                        "month": 12,
                        "employee_code": "EMP-01",
                        "employee_name": "Siti Kasir",
                        "base_salary": 500000,
                        "allowance": 100000,
                        "deduction": 25000,
                        "net_salary": 575000,
                        "status": "PAID",
                    }
                ],
            }
        return {}


def make_session() -> Session:
    return Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=9),
        email="kasir@example.test",
    )


def test_asset_service_full_lifecycle() -> None:
    gateway = FakeGateway()
    service = AssetService(gateway, session=make_session(), device_id=UUID(int=10))  # type: ignore[arg-type]

    assert service.add(
        asset_code="EQ-01",
        name="Komputer Kasir",
        category="Peralatan",
        is_land=False,
        acquisition_date="2026-01-10",
        in_service_date="2026-01-10",
        cost=2400000,
        useful_life_months=48,
    )["status"] == "OK"
    assert service.depreciate_month(year=2026, month=1)["total_depreciation"] == 50000
    assert service.depreciate_catch_up(year=2026, month=12)["total_depreciation"] == 600000
    assert service.dispose(
        asset_id=UUID(int=1),
        disposed_at="2026-12-20",
        proceeds=2000000,
        account_code="1-100",
        reason="Dijual",
    )["gain_loss"] == 200000
    assert service.register()["rows"][0]["book_value"] == 1800000


def test_payroll_service_slip_pdf_and_excel(tmp_path: Path) -> None:
    gateway = FakeGateway()
    service = PayrollService(gateway, session=make_session(), device_id=UUID(int=10))  # type: ignore[arg-type]

    employee_id = UUID(int=2)
    assert service.upsert_employee(
        employee_code="EMP-01",
        name="Siti Kasir",
        position="Kasir",
        base_salary=500000,
        allowance=100000,
        deduction=25000,
    )["status"] == "OK"
    created = service.create_payroll(employee_id=employee_id, year=2026, month=12)
    assert created["net_salary"] == 575000
    assert service.pay(
        payroll_id=UUID(int=3),
        account_code="1-100",
        paid_at="2026-12-25T10:00:00+07:00",
    )["status"] == "OK"
    slip = service.slip(payroll_id=UUID(int=3))
    assert service.history(year=2026)["rows"][0]["employee_name"] == "Siti Kasir"

    output = tmp_path / "slip-gaji.pdf"
    generate_payroll_slip_pdf(
        output,
        slip=slip,
        signature_date=date(2026, 12, 25),
        chairperson_name="Ketua BUMDes",
    )
    text = "\n".join(page.extract_text() or "" for page in PdfReader(output).pages)
    assert "SLIP GAJI" in text
    assert "Siti Kasir" in text
    assert "575.000" in text

    bundle = {
        "trial_balance": {"rows": [], "totals": {"balanced": True}},
        "balance_sheet": {},
        "income_statement": {},
        "cash_flow": {"categories": []},
        "equity_changes": {"rows": []},
        "monthly_recap": {"rows": []},
        "coa": {"rows": []},
        "catalog": {"rows": []},
        "journal": {"rows": []},
        "asset_register": service.register() if False else gateway.rpc("get_asset_register"),
        "payroll": gateway.rpc("get_payroll_history", {"p_year": 2026}),
    }
    excel = tmp_path / "aset-payroll.xlsx"
    generate_excel_report(bundle, excel, period_label="Tahun 2026")
    workbook = load_workbook(excel, data_only=False)
    assert "Daftar Aset" in workbook.sheetnames
    assert "Payroll" in workbook.sheetnames
    assert workbook["Daftar Aset"]["A6"].value == "EQ-01"
    assert workbook["Payroll"]["C6"].value == "Siti Kasir"
