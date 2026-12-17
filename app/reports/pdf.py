"""PDF F4 profesional untuk delapan laporan akuntansi."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Sequence

from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

PAGE_WIDTH = 215 * mm
PAGE_HEIGHT = 330 * mm
LEFT = 15 * mm
RIGHT = 15 * mm
TOP = 20 * mm
BOTTOM = 15 * mm
CONTENT = PAGE_WIDTH - LEFT - RIGHT


@dataclass(frozen=True, slots=True)
class ReportRow:
    label: str
    ref: str = ""
    current: Decimal | int | float | None = None
    comparative: Decimal | int | float | None = None
    bold: bool = False
    indent: int = 0


def _format(value: Decimal | int | float | None) -> str:
    if value is None:
        return ""
    amount = value if isinstance(value, Decimal) else Decimal(str(value))
    rounded = int(amount.quantize(Decimal("1")))
    if rounded < 0:
        return f"({abs(rounded):,})".replace(",", ".")
    return f"{rounded:,}".replace(",", ".")


def _wrap(text: str, font: str, size: float, width: float) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines = [words[0]]
    for word in words[1:]:
        candidate = f"{lines[-1]} {word}"
        if pdfmetrics.stringWidth(candidate, font, size) <= width:
            lines[-1] = candidate
        else:
            lines.append(word)
    return lines


def generate_financial_report_pdf(
    output_path: str | Path,
    *,
    company_name: str,
    report_title: str,
    period_label: str,
    rows: Sequence[ReportRow],
    signature_place: str = "",
    signature_date: date | None = None,
    cashier_name: str = "",
    chairperson_name: str = "",
    dot_leader: bool = False,
    show_comparative: bool = False,
) -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(output), pagesize=(PAGE_WIDTH, PAGE_HEIGHT), pageCompression=1)
    pdf.setTitle(f"{report_title} — {company_name}")
    pdf.setAuthor(company_name)
    pdf.setSubject(period_label)

    regular = "Helvetica"
    bold = "Helvetica-Bold"
    current_width = 30 * mm
    comparative_width = 30 * mm if show_comparative else 0
    ref_width = 15 * mm
    label_width = CONTENT - ref_width - current_width - comparative_width

    def header() -> float:
        pdf.setFont(bold, 12)
        pdf.drawCentredString(PAGE_WIDTH / 2, PAGE_HEIGHT - TOP, company_name)
        pdf.drawCentredString(PAGE_WIDTH / 2, PAGE_HEIGHT - TOP - 6 * mm, report_title.upper())
        pdf.setFont(regular, 10)
        pdf.drawCentredString(PAGE_WIDTH / 2, PAGE_HEIGHT - TOP - 12 * mm, period_label)
        pdf.setFont("Helvetica-Oblique", 9)
        pdf.drawCentredString(
            PAGE_WIDTH / 2,
            PAGE_HEIGHT - TOP - 17 * mm,
            "(Disajikan dalam Rupiah, kecuali dinyatakan lain)",
        )
        y_position = PAGE_HEIGHT - TOP - 24 * mm
        pdf.setFillColor(HexColor("#1F2937"))
        pdf.rect(LEFT, y_position - 5 * mm, CONTENT, 7 * mm, stroke=0, fill=1)
        pdf.setFillColor(HexColor("#FFFFFF"))
        pdf.setFont(bold, 9)
        pdf.drawString(LEFT + 2 * mm, y_position - 3 * mm, "Uraian")
        pdf.drawRightString(LEFT + label_width + ref_width - 2 * mm, y_position - 3 * mm, "Ref")
        pdf.drawRightString(
            LEFT + label_width + ref_width + current_width - 2 * mm,
            y_position - 3 * mm,
            "Kini",
        )
        if show_comparative:
            pdf.drawRightString(
                LEFT + CONTENT - 2 * mm,
                y_position - 3 * mm,
                "Pembanding",
            )
        pdf.setFillColor(HexColor("#111827"))
        return y_position - 9 * mm

    y = header()
    for row in rows:
        font = bold if row.bold else regular
        pdf.setFont(font, 10)
        indent = row.indent * 5 * mm
        label_lines = _wrap(row.label, font, 10, label_width - indent - 3 * mm)
        row_height = max(5 * mm, len(label_lines) * 4.5 * mm + 1 * mm)
        if y - row_height < BOTTOM + 40 * mm:
            pdf.showPage()
            y = header()
        line_y = y
        for line in label_lines:
            pdf.setFont(font, 10)
            pdf.drawString(LEFT + indent, line_y, line)
            if dot_leader and line is label_lines[-1]:
                text_width = pdfmetrics.stringWidth(line, font, 10)
                leader_start = LEFT + indent + text_width + 2 * mm
                leader_end = LEFT + label_width + ref_width - 2 * mm
                if leader_end > leader_start:
                    pdf.setFillColor(HexColor("#9CA3AF"))
                    pdf.setFont(regular, 8)
                    pdf.drawRightString(leader_end, line_y, "." * int((leader_end - leader_start) / 1.7))
                    pdf.setFillColor(HexColor("#111827"))
            line_y -= 4.5 * mm
        pdf.setFont(font, 10)
        if row.ref:
            pdf.drawRightString(LEFT + label_width + ref_width - 2 * mm, y, row.ref)
        if row.current is not None:
            pdf.drawRightString(
                LEFT + label_width + ref_width + current_width - 2 * mm,
                y,
                _format(row.current),
            )
        if show_comparative and row.comparative is not None:
            pdf.drawRightString(LEFT + CONTENT - 2 * mm, y, _format(row.comparative))
        if row.bold:
            pdf.setLineWidth(0.75)
            pdf.line(LEFT, y - 1.5 * mm, PAGE_WIDTH - RIGHT, y - 1.5 * mm)
        y -= row_height

    if y < BOTTOM + 40 * mm:
        pdf.showPage()
        y = PAGE_HEIGHT - TOP - 10 * mm
    pdf.setLineWidth(1.5)
    pdf.line(LEFT, y, PAGE_WIDTH - RIGHT, y)
    y -= 8 * mm
    signature_date = signature_date or date.today()
    pdf.setFont(regular, 10)
    pdf.drawRightString(
        PAGE_WIDTH - RIGHT,
        y,
        f"{signature_place}, {signature_date:%d-%m-%Y}",
    )
    pdf.drawString(LEFT + 10 * mm, y - 6 * mm, "Kasir")
    pdf.drawRightString(PAGE_WIDTH - RIGHT - 10 * mm, y - 6 * mm, "Ketua")
    pdf.setFont(bold, 10)
    pdf.drawString(LEFT + 10 * mm, y - 31 * mm, cashier_name)
    pdf.drawRightString(PAGE_WIDTH - RIGHT - 10 * mm, y - 31 * mm, chairperson_name)

    pdf.bookmarkPage("report")
    pdf.addOutlineEntry(report_title, "report", level=0)
    pdf.showPage()
    pdf.save()
    return output