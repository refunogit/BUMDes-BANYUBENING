"""LPJ F4 28 halaman: 12 LR + 12 Neraca + rekap pajak/bagi hasil + tahunan."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

from app.reports.pdf import BOTTOM, CONTENT, LEFT, PAGE_HEIGHT, PAGE_WIDTH, RIGHT, TOP, _format

MONTH_NAMES = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)


@dataclass(frozen=True, slots=True)
class LPJProfile:
    company_name: str = "BUMDes Banyu Bening"
    signature_place: str = "Banyu Bening"
    cashier_name: str = ""
    chairperson_name: str = ""
    signature_date: date | None = None


@dataclass(frozen=True, slots=True)
class LPJLine:
    label: str
    amount: Decimal | int | float | None = None
    ref: str = ""
    bold: bool = False
    indent: int = 0


def _number(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value or 0))


def _statement_rows(report: Mapping[str, Any]) -> list[LPJLine]:
    rows = [LPJLine("PENDAPATAN", bold=True)]
    for item in report.get("revenue", []):
        rows.append(
            LPJLine(
                str(item.get("name", "")),
                _number(item.get("amount")),
                str(item.get("code", "")),
                indent=1,
            )
        )
    total_revenue = _number(report.get("total_revenue"))
    rows.append(LPJLine("JUMLAH PENDAPATAN", total_revenue, bold=True))
    rows.append(LPJLine("BEBAN", bold=True))
    for item in report.get("expense", []):
        rows.append(
            LPJLine(
                str(item.get("name", "")),
                _number(item.get("amount")),
                str(item.get("code", "")),
                indent=1,
            )
        )
    total_expense = _number(report.get("total_expense"))
    net_income = _number(report.get("net_income", total_revenue - total_expense))
    tax = _number(report.get("tax"))
    omzet = _number(report.get("omzet"))
    rows.extend(
        [
            LPJLine("JUMLAH BEBAN", total_expense, bold=True),
            LPJLine("LABA/RUGI BERSIH", net_income, bold=True),
            LPJLine("Omzet usaha neto"),
            LPJLine("Omzet setelah pajak", omzet - tax, indent=1),
            LPJLine("Laba setelah pajak", net_income, indent=1, bold=True),
        ]
    )
    return rows


def _balance_rows(report: Mapping[str, Any]) -> list[LPJLine]:
    rows = [LPJLine("ASET", bold=True)]
    for item in report.get("assets", []):
        rows.append(
            LPJLine(
                str(item.get("name", "")),
                _number(item.get("amount")),
                str(item.get("code", "")),
                indent=1,
            )
        )
    rows.append(LPJLine("JUMLAH ASET", _number(report.get("total_assets")), bold=True))
    rows.append(LPJLine("LIABILITAS", bold=True))
    for item in report.get("liabilities", []):
        rows.append(
            LPJLine(
                str(item.get("name", "")),
                _number(item.get("amount")),
                str(item.get("code", "")),
                indent=1,
            )
        )
    rows.append(
        LPJLine("JUMLAH LIABILITAS", _number(report.get("total_liabilities")), bold=True)
    )
    rows.append(LPJLine("EKUITAS", bold=True))
    for item in report.get("equity", []):
        rows.append(
            LPJLine(
                str(item.get("name", "")),
                _number(item.get("amount")),
                str(item.get("code", "")),
                indent=1,
            )
        )
    rows.append(
        LPJLine(
            "Laba/rugi tahun berjalan",
            _number(report.get("current_earnings")),
            indent=1,
        )
    )
    rows.extend(
        [
            LPJLine("JUMLAH EKUITAS", _number(report.get("total_equity")), bold=True),
            LPJLine(
                "JUMLAH LIABILITAS + EKUITAS",
                _number(report.get("total_liabilities_equity")),
                bold=True,
            ),
        ]
    )
    return rows


def _recap_rows(
    report: Mapping[str, Any],
    *,
    kind: str,
) -> list[LPJLine]:
    rows: list[LPJLine] = []
    total_amount = Decimal("0")
    for item in report.get("rows", []):
        month = int(item.get("month", 0))
        month_label = MONTH_NAMES[month - 1] if 1 <= month <= 12 else str(month)
        if kind == "PAJAK":
            amount = _number(item.get("tax_amount"))
            rate = _number(item.get("tax_rate")) * 100
            status = str(item.get("tax_status", "BELUM"))
            omzet = _number(item.get("omzet_tax"))
        else:
            amount = _number(item.get("pades_amount"))
            rate = _number(item.get("pades_rate")) * 100
            status = str(item.get("pades_status", "BELUM"))
            omzet = _number(item.get("omzet_pades"))
        total_amount += amount
        rows.append(
            LPJLine(
                f"{month_label} · omzet {int(omzet):,}".replace(",", ".")
                + f" · tarif {rate.normalize()}% · {status}",
                amount,
            )
        )
    rows.append(LPJLine("AKUMULASI 12 BULAN", total_amount, bold=True))
    return rows


class _LPJCanvas:
    def __init__(self, output_path: str | Path, *, profile: LPJProfile, year: int) -> None:
        self.output = Path(output_path)
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.profile = profile
        self.year = year
        self.pdf = canvas.Canvas(
            str(self.output),
            pagesize=(PAGE_WIDTH, PAGE_HEIGHT),
            pageCompression=1,
        )
        self.pdf.setTitle(f"LPJ {year} — {profile.company_name}")
        self.pdf.setAuthor(profile.company_name)
        self.pdf.setSubject(f"Laporan Pertanggungjawaban Tahun {year}")
        self.page = 0

    def _header(self, title: str, subtitle: str) -> float:
        self.page += 1
        page_no = self.page
        bookmark = f"page-{page_no}"
        self.pdf.bookmarkPage(bookmark)
        self.pdf.addOutlineEntry(f"{page_no:02d} · {title}", bookmark, level=0)
        pdf = self.pdf
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawCentredString(PAGE_WIDTH / 2, PAGE_HEIGHT - TOP, self.profile.company_name)
        pdf.drawCentredString(
            PAGE_WIDTH / 2,
            PAGE_HEIGHT - TOP - 6 * 2.834645669,
            f"LPJ TAHUN {self.year} — {title.upper()}",
        )
        pdf.setFont("Helvetica", 9)
        pdf.drawCentredString(
            PAGE_WIDTH / 2,
            PAGE_HEIGHT - TOP - 12 * 2.834645669,
            subtitle,
        )
        pdf.setFont("Helvetica-Oblique", 8)
        pdf.drawCentredString(
            PAGE_WIDTH / 2,
            PAGE_HEIGHT - TOP - 17 * 2.834645669,
            "(Disajikan dalam Rupiah, tanpa lampiran bukti)",
        )
        header_y = PAGE_HEIGHT - TOP - 24 * 2.834645669
        pdf.setFillColor(HexColor("#1F2937"))
        pdf.rect(LEFT, header_y - 5 * 2.834645669, CONTENT, 7 * 2.834645669, stroke=0, fill=1)
        pdf.setFillColor(HexColor("#FFFFFF"))
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(LEFT + 2 * 2.834645669, header_y - 3 * 2.834645669, "Uraian")
        pdf.drawRightString(
            LEFT + CONTENT - 2 * 2.834645669,
            header_y - 3 * 2.834645669,
            f"Halaman {page_no}/28",
        )
        pdf.setFillColor(HexColor("#111827"))
        return header_y - 9 * 2.834645669

    def _signature(self) -> None:
        pdf = self.pdf
        signature_date = self.profile.signature_date or date.today()
        pdf.setLineWidth(0.5)
        pdf.line(LEFT, BOTTOM + 29 * 2.834645669, PAGE_WIDTH - RIGHT, BOTTOM + 29 * 2.834645669)
        pdf.setFont("Helvetica", 8)
        pdf.drawRightString(
            PAGE_WIDTH - RIGHT,
            BOTTOM + 24 * 2.834645669,
            f"{self.profile.signature_place}, {signature_date:%d-%m-%Y}",
        )
        pdf.drawString(LEFT + 10 * 2.834645669, BOTTOM + 19 * 2.834645669, "Kasir")
        pdf.drawRightString(
            PAGE_WIDTH - RIGHT - 10 * 2.834645669,
            BOTTOM + 19 * 2.834645669,
            "Ketua",
        )
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(LEFT + 10 * 2.834645669, BOTTOM + 3 * 2.834645669, self.profile.cashier_name)
        pdf.drawRightString(
            PAGE_WIDTH - RIGHT - 10 * 2.834645669,
            BOTTOM + 3 * 2.834645669,
            self.profile.chairperson_name,
        )

    def draw_page(self, title: str, subtitle: str, rows: Sequence[LPJLine]) -> None:
        pdf = self.pdf
        y = self._header(title, subtitle)
        top_y = y
        bottom_y = BOTTOM + 34 * 2.834645669
        available = top_y - bottom_y
        row_height = min(5.0 * 2.834645669, available / max(len(rows), 1))
        ref_width = 17 * 2.834645669
        amount_width = 35 * 2.834645669
        label_width = CONTENT - ref_width - amount_width
        for index, row in enumerate(rows):
            font = "Helvetica-Bold" if row.bold else "Helvetica"
            size = 9 if row_height >= 4.0 * 2.834645669 else 7.5
            pdf.setFont(font, size)
            label = row.label
            max_width = label_width - row.indent * 5 * 2.834645669 - 2 * 2.834645669
            while pdfmetrics.stringWidth(label, font, size) > max_width and len(label) > 8:
                label = label[:-2]
            if label != row.label:
                label = label[:-1] + "…"
            pdf.drawString(LEFT + row.indent * 5 * 2.834645669, y, label)
            if row.ref:
                pdf.drawRightString(LEFT + label_width + ref_width - 2 * 2.834645669, y, row.ref)
            if row.amount is not None:
                pdf.drawRightString(
                    PAGE_WIDTH - RIGHT - 2 * 2.834645669,
                    y,
                    _format(row.amount),
                )
            if row.bold:
                pdf.setLineWidth(0.4)
                pdf.line(
                    LEFT,
                    y - 1.2 * 2.834645669,
                    PAGE_WIDTH - RIGHT,
                    y - 1.2 * 2.834645669,
                )
            y -= row_height
            if index == len(rows) - 1:
                break
        self._signature()
        pdf.showPage()

    def save(self) -> Path:
        if self.page != 28:
            raise ValueError(f"LPJ harus 28 halaman, terbentuk {self.page}.")
        self.pdf.save()
        return self.output


def generate_lpj_pdf(
    output_path: str | Path,
    *,
    bundle: Mapping[str, Any],
    profile: LPJProfile | None = None,
) -> Path:
    """Bentuk LPJ tepat 28 halaman tanpa cover/pengesahan/daftar isi/bukti."""

    profile = profile or LPJProfile()
    year = int(bundle.get("year", date.today().year))
    months = list(bundle.get("months", []))
    if len(months) != 12:
        raise ValueError("Sumber LPJ harus memuat tepat 12 bulan.")
    document = _LPJCanvas(output_path, profile=profile, year=year)

    # Halaman 1–12: Laba Rugi bulanan.
    for month in months:
        month_number = int(month.get("month", 0))
        month_name = MONTH_NAMES[month_number - 1]
        document.draw_page(
            f"Laba Rugi {month_name}",
            f"Periode {month.get('period_start')} s.d. {month.get('period_end')}",
            _statement_rows(month.get("income_statement", {})),
        )

    # Halaman 13–24: Neraca bulanan.
    for month in months:
        month_number = int(month.get("month", 0))
        month_name = MONTH_NAMES[month_number - 1]
        document.draw_page(
            f"Neraca {month_name}",
            f"Per {month.get('period_end')}",
            _balance_rows(month.get("balance_sheet", {})),
        )

    recap = bundle.get("tax_pades", {})
    # Halaman 25: pajak 12 bulan.
    document.draw_page(
        "Rekap Pajak",
        f"Akumulasi 12 bulan = Σ 12 bulan · Tahun {year}",
        _recap_rows(recap, kind="PAJAK"),
    )
    # Halaman 26: bagi hasil 12 bulan.
    document.draw_page(
        "Rekap Bagi Hasil",
        f"Rekap tahunan sesuai kesepakatan Pemdes · Tahun {year}",
        _recap_rows(recap, kind="PADES"),
    )
    # Halaman 27–28: laporan tahunan.
    document.draw_page(
        "Laba Rugi Tahunan",
        f"Periode 1 Januari s.d. 31 Desember {year}",
        _statement_rows(bundle.get("annual_income_statement", {})),
    )
    document.draw_page(
        "Neraca Tahunan",
        f"Per 31 Desember {year}",
        _balance_rows(bundle.get("annual_balance_sheet", {})),
    )
    return document.save()