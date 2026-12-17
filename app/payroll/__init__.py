"""Layanan karyawan, payroll, dan slip gaji F4."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.reports.pdf import ReportRow, generate_financial_report_pdf
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class PayrollError(RuntimeError):
    """Operasi payroll ditolak server."""


class PayrollService:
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
            raise PayrollError(f"Server payroll menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise PayrollError(f"Respons {name} tidak valid.")
        return result

    def upsert_employee(
        self,
        *,
        employee_code: str,
        name: str,
        position: str = "",
        base_salary: int | float = 500000,
        allowance: int | float = 0,
        deduction: int | float = 0,
        is_active: bool = True,
        employee_id: UUID | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "upsert_employee",
            {
                "p_employee_code": employee_code,
                "p_name": name,
                "p_position": position,
                "p_base_salary": base_salary,
                "p_allowance": allowance,
                "p_deduction": deduction,
                "p_is_active": is_active,
                "p_employee_id": str(employee_id) if employee_id else None,
            },
        )

    def create_payroll(
        self,
        *,
        employee_id: UUID,
        year: int,
        month: int,
        base_salary: int | float | None = None,
        allowance: int | float | None = None,
        deduction: int | float | None = None,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "create_payroll",
            {
                "p_employee_id": str(employee_id),
                "p_year": year,
                "p_month": month,
                "p_base_salary": base_salary,
                "p_allowance": allowance,
                "p_deduction": deduction,
            },
        )

    def pay(
        self,
        *,
        payroll_id: UUID,
        account_code: str,
        paid_at: str,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "pay_payroll",
            {
                "p_payroll_id": str(payroll_id),
                "p_account_code": account_code,
                "p_paid_at": paid_at,
            },
        )

    def slip(self, *, payroll_id: UUID) -> Mapping[str, Any]:
        return self._rpc("get_payroll_slip", {"p_payroll_id": str(payroll_id)})

    def history(self, *, year: int) -> Mapping[str, Any]:
        return self._rpc("get_payroll_history", {"p_year": year})


def generate_payroll_slip_pdf(
    output_path: str | Path,
    *,
    slip: Mapping[str, Any],
    company_name: str = "BUMDes Banyu Bening",
    signature_place: str = "Banyu Bening",
    signature_date: date | None = None,
    chairperson_name: str = "",
) -> Path:
    month = int(slip.get("month", 1))
    year = int(slip.get("year", date.today().year))
    rows = [
        ReportRow("Karyawan", str(slip.get("employee_name", "")), bold=True),
        ReportRow("Kode", str(slip.get("employee_code", ""))),
        ReportRow("Jabatan", str(slip.get("position", ""))),
        ReportRow("Gaji pokok", "", int(slip.get("base_salary", 0))),
        ReportRow("Tunjangan", "", int(slip.get("allowance", 0))),
        ReportRow("Potongan", "", -int(slip.get("deduction", 0))),
        ReportRow("GAJI BERSIH", "", int(slip.get("net_salary", 0)), bold=True),
        ReportRow("Status", str(slip.get("status", ""))),
    ]
    return generate_financial_report_pdf(
        output_path,
        company_name=company_name,
        report_title="Slip Gaji",
        period_label=f"Periode {month:02d}-{year} · {slip.get('employee_name', '')}",
        rows=rows,
        signature_place=signature_place,
        signature_date=signature_date,
        cashier_name=str(slip.get("employee_name", "")),
        chairperson_name=chairperson_name,
        dot_leader=True,
    )