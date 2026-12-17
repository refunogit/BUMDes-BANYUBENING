"""Generator PDF invoice F4 (215×330 mm) untuk piutang/invoice Pemdes.

PDF dibuat di klien dengan teks selectable, lalu dapat diunggah ke Drive.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Sequence

from reportlab.lib.colors import HexColor, white
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

PAGE_WIDTH = 215 * mm
PAGE_HEIGHT = 330 * mm
MARGIN_LEFT = 20 * mm
MARGIN_RIGHT = 20 * mm
MARGIN_TOP = 15 * mm
MARGIN_BOTTOM = 15 * mm
CONTENT_WIDTH = PAGE_WIDTH - MARGIN_LEFT - MARGIN_RIGHT


@dataclass(frozen=True, slots=True)
class InvoiceItem:
    code: str
    name: str
    quantity: Decimal
    unit_price: Decimal
    total: Decimal


@dataclass(frozen=True, slots=True)
class InvoiceDocument:
    company_name: str
    company_address: str
    company_phone: str
    company_email: str
    customer_name: str
    invoice_no: str
    reference: str
    invoice_date: date
    due_date: date
    status: str
    items: tuple[InvoiceItem, ...]
    subtotal: Decimal
    discount: Decimal
    total: Decimal
    paid: Decimal
    outstanding: Decimal
    notes: str = ""
    terms: tuple[str, ...] = ()
    signature_place: str = ""
    signature_name: str = ""
    logo_path: str | None = None
    title: str = "INVOICE"


def _money(value: Decimal) -> str:
    return f"Rp {int(value.quantize(Decimal('1'))):,}".replace(",", ".")


def _wrap(text: str, font_name: str, font_size: float, max_width: float) -> list[str]:
    words = str(text).split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if pdfmetrics.stringWidth(candidate, font_name, font_size) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _draw_wrapped(
    pdf: canvas.Canvas,
    text: str,
    x: float,
    y: float,
    *,
    font_name: str,
    font_size: float,
    max_width: float,
    leading: float | None = None,
) -> float:
    pdf.setFont(font_name, font_size)
    step = leading or font_size * 1.25
    for line in _wrap(text, font_name, font_size, max_width):
        pdf.drawString(x, y, line)
        y -= step
    return y


def generate_invoice_pdf(document: InvoiceDocument, output_path: str | Path) -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(output), pagesize=(PAGE_WIDTH, PAGE_HEIGHT), pageCompression=1)
    pdf.setTitle(f"{document.title} {document.invoice_no}")
    pdf.setAuthor(document.company_name)
    pdf.setSubject("Invoice piutang BUMDes Banyu Bening")

    regular = "Helvetica"
    bold = "Helvetica-Bold"
    y = PAGE_HEIGHT - MARGIN_TOP

    logo_width = 25 * mm
    if document.logo_path and Path(document.logo_path).exists():
        try:
            pdf.drawImage(
                document.logo_path,
                MARGIN_LEFT,
                y - logo_width,
                width=logo_width,
                height=logo_width,
                preserveAspectRatio=True,
                mask="auto",
            )
        except Exception:
            pass

    text_x = MARGIN_LEFT + logo_width + 5 * mm
    pdf.setFont(bold, 14)
    pdf.drawString(text_x, y - 5 * mm, document.company_name)
    pdf.setFont(regular, 9)
    pdf.drawString(text_x, y - 10 * mm, document.company_address)
    pdf.drawString(
        text_x,
        y - 14 * mm,
        f"Telp: {document.company_phone}  Email: {document.company_email}",
    )

    pdf.setFont(bold, 24)
    pdf.drawRightString(PAGE_WIDTH - MARGIN_RIGHT, y - 5 * mm, document.title)
    pdf.setFont(regular, 9)
    right_x = PAGE_WIDTH - MARGIN_RIGHT
    pdf.drawRightString(right_x, y - 12 * mm, f"Referensi: {document.reference}")
    pdf.drawRightString(right_x, y - 16 * mm, f"Tanggal: {document.invoice_date:%d-%m-%Y}")
    pdf.drawRightString(right_x, y - 20 * mm, f"Jatuh Tempo: {document.due_date:%d-%m-%Y}")
    pdf.drawRightString(right_x, y - 24 * mm, f"Status: {document.status}")

    y -= 32 * mm
    pdf.setLineWidth(1)
    pdf.line(MARGIN_LEFT, y, PAGE_WIDTH - MARGIN_RIGHT, y)
    y -= 7 * mm
    pdf.setFont(bold, 10)
    pdf.drawString(MARGIN_LEFT, y, "INFO PERUSAHAAN")
    pdf.drawString(MARGIN_LEFT + CONTENT_WIDTH / 2, y, "TAGIHAN UNTUK")
    pdf.setLineWidth(0.75)
    pdf.line(MARGIN_LEFT, y - 1.5 * mm, MARGIN_LEFT + 42 * mm, y - 1.5 * mm)
    pdf.line(
        MARGIN_LEFT + CONTENT_WIDTH / 2,
        y - 1.5 * mm,
        MARGIN_LEFT + CONTENT_WIDTH / 2 + 42 * mm,
        y - 1.5 * mm,
    )
    y -= 6 * mm
    pdf.setFont(regular, 9)
    pdf.drawString(MARGIN_LEFT, y, document.company_name)
    pdf.drawString(MARGIN_LEFT + CONTENT_WIDTH / 2, y, document.customer_name)

    y -= 10 * mm
    column_widths = [8 * mm, 30 * mm, 72 * mm, 15 * mm, 25 * mm, 25 * mm]
    headers = ["No", "Kode", "Nama", "QTY", "Harga", "Total"]
    pdf.setFillColor(HexColor("#1F2937"))
    pdf.rect(MARGIN_LEFT, y - 6 * mm, CONTENT_WIDTH, 7 * mm, stroke=0, fill=1)
    pdf.setFillColor(white)
    pdf.setFont(bold, 9)
    x = MARGIN_LEFT
    for index, (header, width) in enumerate(zip(headers, column_widths)):
        if index >= 3:
            pdf.drawRightString(x + width - 2 * mm, y - 4 * mm, header)
        else:
            pdf.drawString(x + 2 * mm, y - 4 * mm, header)
        x += width
    y -= 7 * mm

    pdf.setFillColor(HexColor("#111827"))
    pdf.setFont(regular, 9)
    for index, item in enumerate(document.items, start=1):
        row_height = 7 * mm
        wrapped_name = _wrap(item.name, regular, 9, column_widths[2] - 4 * mm)
        row_height = max(row_height, (len(wrapped_name) * 4 + 4) * mm)
        if y - row_height < MARGIN_BOTTOM + 65 * mm:
            pdf.showPage()
            y = PAGE_HEIGHT - MARGIN_TOP
            pdf.setFont(regular, 9)
        x = MARGIN_LEFT
        pdf.drawString(x + 2 * mm, y - 4 * mm, str(index))
        x += column_widths[0]
        pdf.drawString(x + 2 * mm, y - 4 * mm, item.code)
        x += column_widths[1]
        line_y = y - 4 * mm
        for line in wrapped_name:
            pdf.drawString(x + 2 * mm, line_y, line)
            line_y -= 4 * mm
        x += column_widths[2]
        pdf.drawRightString(x + column_widths[3] - 2 * mm, y - 4 * mm, f"{item.quantity.normalize()}")
        x += column_widths[3]
        pdf.drawRightString(x + column_widths[4] - 2 * mm, y - 4 * mm, _money(item.unit_price))
        x += column_widths[4]
        pdf.drawRightString(x + column_widths[5] - 2 * mm, y - 4 * mm, _money(item.total))
        y -= row_height
        pdf.setStrokeColor(HexColor("#D1D5DB"))
        pdf.setLineWidth(0.3)
        pdf.line(MARGIN_LEFT, y, PAGE_WIDTH - MARGIN_RIGHT, y)

    y -= 6 * mm
    totals_width = 60 * mm
    totals_x = PAGE_WIDTH - MARGIN_RIGHT - totals_width
    notes_width = CONTENT_WIDTH - totals_width - 8 * mm
    notes_y = y
    pdf.setFont(bold, 9)
    pdf.drawString(MARGIN_LEFT, y, "Keterangan")
    pdf.setFont(regular, 9)
    y = _draw_wrapped(
        pdf,
        document.notes or "-",
        MARGIN_LEFT,
        y - 5 * mm,
        font_name=regular,
        font_size=9,
        max_width=notes_width,
    )
    if document.terms:
        y -= 3 * mm
        pdf.setFont(bold, 9)
        pdf.drawString(MARGIN_LEFT, y, "Syarat")
        y -= 5 * mm
        for index, term in enumerate(document.terms, start=1):
            y = _draw_wrapped(
                pdf,
                f"{index}. {term}",
                MARGIN_LEFT,
                y,
                font_name=regular,
                font_size=9,
                max_width=notes_width,
            )

    total_y = notes_y
    for label, value, is_bold in (
        ("Subtotal", document.subtotal, False),
        ("Diskon", document.discount, False),
        ("Total", document.total, True),
        ("Terbayar", document.paid, False),
        ("Sisa", document.outstanding, True),
    ):
        pdf.setFont(bold if is_bold else regular, 10 if is_bold else 9)
        if label == "Sisa":
            pdf.setFillColor(HexColor("#B91C1C"))
        pdf.drawString(totals_x, total_y, label)
        pdf.drawRightString(PAGE_WIDTH - MARGIN_RIGHT, total_y, _money(value))
        total_y -= 5 * mm
    pdf.setFillColor(HexColor("#111827"))

    signature_y = max(MARGIN_BOTTOM + 25 * mm, min(y, total_y) - 10 * mm)
    pdf.setFont(regular, 9)
    pdf.drawRightString(
        PAGE_WIDTH - MARGIN_RIGHT,
        signature_y,
        f"{document.signature_place}, {document.invoice_date:%d-%m-%Y}",
    )
    pdf.setFont(bold, 9)
    pdf.drawRightString(PAGE_WIDTH - MARGIN_RIGHT, signature_y - 5 * mm, document.signature_name)
    pdf.setFont(regular, 9)
    pdf.drawRightString(PAGE_WIDTH - MARGIN_RIGHT, signature_y - 25 * mm, "Stempel BUMDes")
    pdf.drawRightString(PAGE_WIDTH - MARGIN_RIGHT, signature_y - 30 * mm, "( Pengurus BUMDes )")

    pdf.bookmarkPage("invoice")
    pdf.addOutlineEntry(f"Invoice {document.invoice_no}", "invoice", level=0)
    pdf.showPage()
    pdf.save()
    return output
