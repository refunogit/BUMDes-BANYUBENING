"""Excel laporan dengan rumus hidup antar sheet, format rupiah, dan header terkunci."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Protection
from openpyxl.utils import get_column_letter

CURRENCY_FORMAT = '#.##0'
HEADER_FILL = PatternFill("solid", fgColor="1F2937")
HEADER_FONT = Font(color="FFFFFF", bold=True)


def _set_headers(sheet: Any, headers: Sequence[str], *, title: str, period: str) -> int:
    sheet["A1"] = title
    sheet["A1"].font = Font(bold=True, size=14)
    sheet["A2"] = period
    sheet["A3"] = "(Disajikan dalam Rupiah, kecuali dinyatakan lain)"
    header_row = 5
    for column, header in enumerate(headers, start=1):
        cell = sheet.cell(header_row, column, header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")
        cell.protection = Protection(locked=True)
    sheet.freeze_panes = f"A{header_row + 1}"
    sheet.protection.sheet = True
    sheet.protection.selectLockedCells = False
    sheet.protection.selectUnlockedCells = False
    return header_row + 1


def _unlock(cell: Any) -> None:
    cell.protection = Protection(locked=False)


def _write_rows(sheet: Any, rows: Sequence[Sequence[Any]], start_row: int) -> None:
    for row_index, values in enumerate(rows, start=start_row):
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row_index, column, value)
            _unlock(cell)
            if isinstance(value, (int, float)) or (
                isinstance(value, str) and value.startswith("=")
            ):
                cell.number_format = CURRENCY_FORMAT


def _autosize(sheet: Any, max_width: int = 55) -> None:
    for column in range(1, sheet.max_column + 1):
        letter = get_column_letter(column)
        width = 10
        for cell in sheet[letter]:
            if cell.value is not None:
                width = max(width, min(max_width, len(str(cell.value)) + 2))
        sheet.column_dimensions[letter].width = width


def _trial_balance_rows(payload: Mapping[str, Any]) -> list[list[Any]]:
    rows = []
    for row in payload.get("rows", []):
        rows.append(
            [
                row.get("code"),
                row.get("name"),
                row.get("opening_balance", 0),
                row.get("debit", 0),
                row.get("credit", 0),
                row.get("closing_balance", 0),
            ]
        )
    return rows


def _income_rows(payload: Mapping[str, Any], trial_row_map: Mapping[str, int]) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for section, key in (("PENDAPATAN", "revenue"),
                         ("BEBAN", "expense")):
        rows.append([section, "", "", "", "", ""])
        for row in payload.get(key, []):
            code = row.get("code")
            source_row = trial_row_map.get(code)
            formula = f"='Neraca Saldo'!F{source_row}" if source_row else row.get("amount", 0)
            rows.append([row.get("name"), code, "", "", "", formula])
    return rows


def _balance_rows(
    payload: Mapping[str, Any],
    trial_row_map: Mapping[str, int],
    income_net_row: int,
) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for section, key in (
        ("ASET", "assets"),
        ("LIABILITAS", "liabilities"),
        ("EKUITAS", "equity"),
    ):
        rows.append([section, "", "", "", "", ""])
        section_normal = "DEBIT" if section == "ASET" else "CREDIT"
        for row in payload.get(key, []):
            code = row.get("code")
            source_row = trial_row_map.get(code)
            sign = "-" if row.get("normal_balance") != section_normal else ""
            formula = (
                f"={sign}'Neraca Saldo'!F{source_row}"
                if source_row
                else row.get("amount", 0)
            )
            rows.append([row.get("name"), code, "", "", "", formula])
    rows.append(
        [
            "LABA BERJALAN",
            "3-900",
            "",
            "",
            "",
            f"='Laba Rugi'!F{income_net_row}",
        ]
    )
    return rows


def generate_excel_report(
    bundle: Mapping[str, Mapping[str, Any]],
    output_path: str | Path,
    *,
    company_name: str = "BUMDes Banyu Bening",
    period_label: str = "",
) -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    workbook.properties.title = f"Laporan {company_name}"
    workbook.properties.creator = company_name
    workbook.properties.description = "Laporan akuntansi dengan rumus hidup antar sheet"
    default_sheet = workbook.active
    workbook.remove(default_sheet)

    trial = bundle.get("trial_balance", {})
    trial_sheet = workbook.create_sheet("Neraca Saldo")
    trial_headers = ["Kode", "Nama Akun", "Saldo Awal", "Debit", "Kredit", "Saldo Akhir"]
    start = _set_headers(
        trial_sheet,
        trial_headers,
        title=f"NERACA SALDO — {company_name}",
        period=period_label,
    )
    trial_rows = _trial_balance_rows(trial)
    _write_rows(trial_sheet, trial_rows, start)
    total_row = start + len(trial_rows)
    trial_sheet.cell(total_row, 1, "TOTAL")
    for column in range(3, 7):
        letter = get_column_letter(column)
        cell = trial_sheet.cell(total_row, column, f"=SUM({letter}{start}:{letter}{total_row - 1})")
        cell.number_format = CURRENCY_FORMAT
        cell.font = Font(bold=True)
        _unlock(cell)
    _autosize(trial_sheet)
    trial_row_map = {
        str(row[0]): start + index for index, row in enumerate(trial_rows)
    }

    income = dict(bundle.get("income_statement", {}))
    income_sheet = workbook.create_sheet("Laba Rugi")
    income_headers = ["Uraian", "Ref", "", "", "", "Jumlah"]
    income_start = _set_headers(
        income_sheet,
        income_headers,
        title=f"LABA RUGI — {company_name}",
        period=period_label,
    )
    income_rows = _income_rows(income, trial_row_map)
    _write_rows(income_sheet, income_rows, income_start)
    revenue_count = 1 + len(income.get("revenue", []))
    expense_count = 1 + len(income.get("expense", []))
    revenue_total_row = income_start + revenue_count
    expense_total_row = revenue_total_row + expense_count + 1
    net_row = expense_total_row + 1
    income_sheet.cell(revenue_total_row, 1, "TOTAL PENDAPATAN")
    income_sheet.cell(
        revenue_total_row,
        6,
        f"=SUM(F{income_start + 1}:F{revenue_total_row - 1})",
    )
    income_sheet.cell(expense_total_row, 1, "TOTAL BEBAN")
    income_sheet.cell(
        expense_total_row,
        6,
        f"=SUM(F{revenue_total_row + 2}:F{expense_total_row - 1})",
    )
    income_sheet.cell(net_row, 1, "LABA BERSIH SETELAH PAJAK")
    income_sheet.cell(net_row, 6, f"=F{revenue_total_row}-F{expense_total_row}")
    for row in (revenue_total_row, expense_total_row, net_row):
        income_sheet.cell(row, 6).number_format = CURRENCY_FORMAT
        income_sheet.cell(row, 6).font = Font(bold=True)
        _unlock(income_sheet.cell(row, 6))
    _autosize(income_sheet)

    balance = bundle.get("balance_sheet", {})
    balance_sheet = workbook.create_sheet("Neraca")
    balance_headers = ["Uraian", "Ref", "", "", "", "Jumlah"]
    balance_start = _set_headers(
        balance_sheet,
        balance_headers,
        title=f"NERACA — {company_name}",
        period=period_label,
    )
    balance_rows = _balance_rows(balance, trial_row_map, net_row)
    _write_rows(balance_sheet, balance_rows, balance_start)
    _autosize(balance_sheet)

    cash_flow = bundle.get("cash_flow", {})
    cash_sheet = workbook.create_sheet("Arus Kas")
    cash_start = _set_headers(
        cash_sheet,
        ["Kategori", "Arus Kas Neto"],
        title=f"ARUS KAS — {company_name}",
        period=period_label,
    )
    cash_rows = [
        [row.get("category"), row.get("net_cash_flow", 0)]
        for row in cash_flow.get("categories", [])
    ]
    _write_rows(cash_sheet, cash_rows, cash_start)
    cash_sheet.cell(cash_start + len(cash_rows) + 1, 1, "Kas Awal")
    cash_sheet.cell(cash_start + len(cash_rows) + 1, 2, cash_flow.get("opening_cash", 0))
    cash_sheet.cell(cash_start + len(cash_rows) + 2, 1, "Kas Akhir")
    cash_sheet.cell(
        cash_start + len(cash_rows) + 2,
        2,
        f"=B{cash_start + len(cash_rows) + 1}+SUM(B{cash_start}:B{cash_start + len(cash_rows) - 1})",
    )
    _autosize(cash_sheet)

    equity = bundle.get("equity_changes", {})
    equity_sheet = workbook.create_sheet("Perubahan Ekuitas")
    equity_start = _set_headers(
        equity_sheet,
        ["Uraian", "Ref", "Pergerakan"],
        title=f"PERUBAHAN EKUITAS — {company_name}",
        period=period_label,
    )
    equity_rows = [
        [row.get("name"), row.get("code"), row.get("movement", 0)]
        for row in equity.get("rows", [])
    ]
    equity_rows.append(["Laba bersih periode berjalan", "", "='Laba Rugi'!F" + str(net_row)])
    _write_rows(equity_sheet, equity_rows, equity_start)
    _autosize(equity_sheet)

    recap = bundle.get("monthly_recap", {})
    recap_sheet = workbook.create_sheet("Rekap Transaksi")
    recap_start = _set_headers(
        recap_sheet,
        ["Tanggal", "Jumlah Nota", "Subtotal", "Diskon", "Total", "HPP", "Margin Kotor"],
        title=f"REKAP TRANSAKSI BULANAN — {company_name}",
        period=period_label,
    )
    recap_rows = [
        [
            row.get("date"),
            row.get("transaction_count", 0),
            row.get("subtotal", 0),
            row.get("discount", 0),
            row.get("total", 0),
            row.get("hpp", 0),
            row.get("gross_margin", 0),
        ]
        for row in recap.get("rows", [])
    ]
    _write_rows(recap_sheet, recap_rows, recap_start)
    _autosize(recap_sheet)

    coa = bundle.get("coa", {})
    coa_sheet = workbook.create_sheet("COA")
    coa_start = _set_headers(
        coa_sheet,
        ["Kode", "Nama", "Tipe", "Saldo Normal", "Sistem", "Aktif"],
        title=f"CHART OF ACCOUNTS — {company_name}",
        period=period_label,
    )
    _write_rows(
        coa_sheet,
        [
            [
                row.get("code"),
                row.get("name"),
                row.get("account_type"),
                row.get("normal_balance"),
                row.get("is_system"),
                row.get("is_active"),
            ]
            for row in coa.get("rows", [])
        ],
        coa_start,
    )
    _autosize(coa_sheet)

    catalog = bundle.get("catalog", {})
    catalog_sheet = workbook.create_sheet("Katalog Barang")
    catalog_start = _set_headers(
        catalog_sheet,
        ["Kode", "Nama", "Kategori", "Satuan", "HPP", "Harga", "Stok", "Minimum", "Barcode"],
        title=f"KATALOG BARANG — {company_name}",
        period=period_label,
    )
    _write_rows(
        catalog_sheet,
        [
            [
                row.get("code"),
                row.get("name"),
                row.get("category"),
                row.get("unit"),
                row.get("hpp", 0),
                row.get("price", 0),
                row.get("stock", 0),
                row.get("minimum_stock", 0),
                row.get("barcode"),
            ]
            for row in catalog.get("rows", [])
        ],
        catalog_start,
    )
    _autosize(catalog_sheet)

    journal = bundle.get("journal", {})
    journal_sheet = workbook.create_sheet("Jurnal & Buku Besar")
    journal_start = _set_headers(
        journal_sheet,
        ["Tanggal", "No Jurnal", "Sumber", "Akun", "Uraian", "Debit", "Kredit"],
        title=f"JURNAL & BUKU BESAR — {company_name}",
        period=period_label,
    )
    _write_rows(
        journal_sheet,
        [
            [
                row.get("journal_date"),
                row.get("journal_no"),
                row.get("source_type"),
                row.get("account_code"),
                row.get("line_description") or row.get("description"),
                row.get("debit", 0),
                row.get("credit", 0),
            ]
            for row in journal.get("rows", [])
        ],
        journal_start,
    )
    _autosize(journal_sheet)

    asset_register = bundle.get("asset_register", {})
    if asset_register:
        asset_sheet = workbook.create_sheet("Daftar Aset")
        asset_start = _set_headers(
            asset_sheet,
            [
                "Kode", "Nama", "Kategori", "Tanggal Perolehan", "Biaya",
                "Akumulasi Penyusutan", "Nilai Buku", "Umur (bulan)", "Status",
            ],
            title=f"DAFTAR ASET — {company_name}",
            period=period_label,
        )
        _write_rows(
            asset_sheet,
            [
                [
                    row.get("asset_code"),
                    row.get("name"),
                    row.get("category"),
                    row.get("acquisition_date"),
                    row.get("acquisition_cost", 0),
                    row.get("accumulated_depreciation", 0),
                    row.get("book_value", 0),
                    row.get("useful_life_months"),
                    row.get("status"),
                ]
                for row in asset_register.get("rows", [])
            ],
            asset_start,
        )
        _autosize(asset_sheet)

    payroll = bundle.get("payroll", {})
    if payroll:
        payroll_sheet = workbook.create_sheet("Payroll")
        payroll_start = _set_headers(
            payroll_sheet,
            [
                "Bulan", "Kode", "Nama", "Gaji Pokok", "Tunjangan",
                "Potongan", "Gaji Bersih", "Status",
            ],
            title=f"RIWAYAT PAYROLL — {company_name}",
            period=period_label,
        )
        _write_rows(
            payroll_sheet,
            [
                [
                    row.get("month"),
                    row.get("employee_code"),
                    row.get("employee_name"),
                    row.get("base_salary", 0),
                    row.get("allowance", 0),
                    row.get("deduction", 0),
                    row.get("net_salary", 0),
                    row.get("status"),
                ]
                for row in payroll.get("rows", [])
            ],
            payroll_start,
        )
        _autosize(payroll_sheet)

    workbook.save(output)
    return output