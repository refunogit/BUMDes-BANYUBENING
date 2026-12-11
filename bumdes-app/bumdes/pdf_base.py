"""Fondasi dokumen PDF F4 (215 x 330 mm) dengan kop BUMDes."""
from __future__ import annotations

import os
from datetime import datetime
from xml.sax.saxutils import escape as _esc

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import mm
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm as U
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

F4 = (215 * mm, 330 * mm)
PAGE_W, PAGE_H = F4
MARGIN_L = MARGIN_R = 15 * mm
MARGIN_TOP = 40 * mm
MARGIN_BOTTOM = 20 * mm
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R

INK = colors.HexColor("#111827")
MUTED = colors.HexColor("#6B7280")
LINE = colors.HexColor("#D1D5DB")
SOFT = colors.HexColor("#F3F4F6")
ACCENT = colors.HexColor("#0F766E")
ACCENT_SOFT = colors.HexColor("#CCFBF1")
HEAD_BG = colors.HexColor("#0F766E")

FONT_DIR = None
for d in [
    os.path.join(os.path.dirname(__file__), "fonts"),
    "C:/Windows/Fonts",
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
    "/Library/Fonts",
]:
    if os.path.isdir(d):
        for name in ("DejaVuSans.ttf", "LiberationSans-Regular.ttf", "arial.ttf", "segoeui.ttf"):
            if os.path.exists(os.path.join(d, name)):
                FONT_DIR = d
                break
    if FONT_DIR:
        break

FONT = "Helvetica"
FONT_B = "Helvetica-Bold"
FONT_I = "Helvetica-Oblique"


def register_fonts():
    global FONT, FONT_B, FONT_I
    if not FONT_DIR:
        return
    pairs = [
        ("DejaVu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf"),
        ("Liberation", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "LiberationSans-Italic.ttf"),
        ("Arial", "arial.ttf", "arialbd.ttf", "ariali.ttf"),
        ("SegoeUI", "segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf"),
    ]
    for family, reg, bold, italic in pairs:
        p_reg = os.path.join(FONT_DIR, reg)
        p_bold = os.path.join(FONT_DIR, bold)
        if os.path.exists(p_reg) and os.path.exists(p_bold):
            try:
                pdfmetrics.registerFont(TTFont(family, p_reg))
                pdfmetrics.registerFont(TTFont(f"{family}-Bold", p_bold))
                FONT, FONT_B = family, f"{family}-Bold"
                FONT_I = family
                if os.path.exists(os.path.join(FONT_DIR, italic)):
                    pdfmetrics.registerFont(TTFont(f"{family}-Italic", os.path.join(FONT_DIR, italic)))
                    FONT_I = f"{family}-Italic"
                return
            except Exception:
                continue


register_fonts()

ss = getSampleStyleSheet()
STY = {
    "title": ParagraphStyle("title", fontName=FONT_B, fontSize=13, leading=17, alignment=TA_CENTER,
                            textColor=INK, spaceAfter=2),
    "subtitle": ParagraphStyle("subtitle", fontName=FONT, fontSize=9, leading=12, alignment=TA_CENTER,
                               textColor=MUTED, spaceAfter=8),
    "body": ParagraphStyle("body", fontName=FONT, fontSize=8.6, leading=12, textColor=INK),
    "small": ParagraphStyle("small", fontName=FONT, fontSize=7.8, leading=10.5, textColor=INK),
    "muted": ParagraphStyle("muted", fontName=FONT, fontSize=7.8, leading=10.5, textColor=MUTED),
    "right": ParagraphStyle("right", fontName=FONT, fontSize=8.6, leading=12, alignment=TA_RIGHT),
    "center": ParagraphStyle("center", fontName=FONT, fontSize=8.6, leading=12, alignment=TA_CENTER),
    "head": ParagraphStyle("head", fontName=FONT_B, fontSize=8, leading=10.5, alignment=TA_CENTER,
                           textColor=colors.white),
    "section": ParagraphStyle("section", fontName=FONT_B, fontSize=8.6, leading=11.5, textColor=INK),
}


def esc(text) -> str:
    return _esc(str(text if text is not None else ""))


def P(text, style="body") -> Paragraph:
    return Paragraph(text if str(text).startswith("<") else esc(text), STY[style])


def n(value) -> str:
    """Format angka Indonesia tanpa Rp."""
    try:
        value = int(round(float(value)))
    except (TypeError, ValueError):
        value = 0
    sign = "-" if value < 0 else ""
    return f"{sign}{abs(value):,}".replace(",", ".")


def rp(value) -> str:
    return f"Rp {n(value)}"


def tanggal_id(value: str | None) -> str:
    from .timeutil import BULAN, parse_dt
    dt = parse_dt(value) if value else datetime.now()
    return f"{dt.day} {BULAN[dt.month - 1]} {dt.year}"


def tanggal_short(value: str | None) -> str:
    from .timeutil import parse_dt
    dt = parse_dt(value) if value else datetime.now()
    return dt.strftime("%d/%m/%Y")


def logo_path(settings: dict) -> str | None:
    p = settings.get("logo_path")
    if p and os.path.exists(p):
        return p
    if os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "logo.png")):
        return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "logo.png")
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    fallback = os.path.join(here, "assets", "logo.png")
    if os.path.exists(fallback):
        return fallback
    alt = os.path.join(here, "web", "assets", "logo.png")
    return alt if os.path.exists(alt) else None


def _draw_kop(canvas, settings: dict, title: str | None = None):
    canvas.saveState()
    w, h = PAGE_W, PAGE_H
    x = MARGIN_L
    logo_h = 23 * mm
    logo_w = logo_h
    lp = logo_path(settings)
    if lp:
        try:
            img = Image(lp)
            iw, ih = img.imageWidth, img.imageHeight
            scale = min(logo_w / iw, logo_h / ih)
            canvas.drawImage(lp, x, h - 15 * mm - logo_h, width=iw * scale, height=ih * scale,
                             preserveAspectRatio=True, mask="auto")
        except Exception:
            pass
    text_x = x + logo_w + 6 * mm
    canvas.setFillColor(INK)
    canvas.setFont(FONT_B, 14.5)
    canvas.drawString(text_x, h - 22.5 * mm, str(settings.get("nama_bumdes", "BUMDes Banyu Bening")).upper())
    canvas.setFont(FONT_B, 8.6)
    canvas.setFillColor(ACCENT)
    canvas.drawString(text_x, h - 27.4 * mm, settings.get("subjudul_bumdes", "Unit Usaha Terpadu"))
    canvas.setFillColor(MUTED)
    canvas.setFont(FONT, 7.6)
    alamat = (f"{settings.get('alamat_bumdes','')}, Desa {settings.get('desa','')}, "
              f"Kec. {settings.get('kecamatan','')}, Kab. {settings.get('kabupaten','')} "
              f"{settings.get('kode_pos','')}")
    canvas.drawString(text_x, h - 31.4 * mm, alamat[:110])
    kontak = (f"Telp. {settings.get('telp_bumdes','')}  |  Email: {settings.get('email_bumdes','')} "
              f"|  {settings.get('website_bumdes','')}")
    canvas.drawString(text_x, h - 35 * mm, kontak[:118])
    canvas.setStrokeColor(ACCENT)
    canvas.setLineWidth(1.4)
    canvas.line(MARGIN_L, h - 37.6 * mm, w - MARGIN_R, h - 37.6 * mm)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN_L, h - 38.5 * mm, w - MARGIN_R, h - 38.5 * mm)
    canvas.setFont(FONT, 7)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(w - MARGIN_R, 11 * mm, f"Dicetak oleh Aplikasi {settings.get('nama_aplikasi','BUMDes')} • {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    canvas.restoreState()


class NumberedCanvas:
    """Canvas maker yang menambahkan 'Halaman x dari y'."""

    @staticmethod
    def make(settings: dict, title: str = "", kop: bool = True):
        class _Canvas(__import__("reportlab.pdfgen.canvas", fromlist=["Canvas"]).Canvas):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self._saved = []

            def showPage(self):
                self._saved.append(dict(self.__dict__))
                self._startPage()

            def save(self):
                total = len(self._saved)
                for state in self._saved:
                    self.__dict__.update(state)
                    self._footer(total)
                    super().showPage()
                super().save()

            def _footer(self, total):
                self.saveState()
                self.setFont(FONT, 7.5)
                self.setFillColor(MUTED)
                if title:
                    self.drawString(MARGIN_L, 7.5 * mm, title[:80])
                self.drawRightString(PAGE_W - MARGIN_R, 8 * mm, f"Halaman {self._pageNumber} dari {total}")
                self.setStrokeColor(LINE)
                self.setLineWidth(0.4)
                self.line(MARGIN_L, 10.5 * mm, PAGE_W - MARGIN_R, 10.5 * mm)
                self.restoreState()
        return _Canvas


def build_table(data, col_widths_mm, header_rows=1, row_styles=None, font_size=8.2,
                align=None, zebra=True, cell_padding=4):
    """Tabel standar laporan."""
    total_w = sum(col_widths_mm) * mm
    if total_w > CONTENT_W:
        factor = CONTENT_W / total_w
        col_widths_mm = [w * factor for w in col_widths_mm]
    widths = [w * mm for w in col_widths_mm]
    table = Table(data, colWidths=widths, repeatRows=header_rows)
    style = [
        ("FONTNAME", (0, 0), (-1, -1), FONT),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), cell_padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), cell_padding),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), 0.35, LINE),
    ]
    if header_rows:
        style += [
            ("BACKGROUND", (0, 0), (-1, header_rows - 1), HEAD_BG),
            ("TEXTCOLOR", (0, 0), (-1, header_rows - 1), colors.white),
            ("FONTNAME", (0, 0), (-1, header_rows - 1), FONT_B),
            ("FONTSIZE", (0, 0), (-1, header_rows - 1), font_size - 0.2),
        ]
    if row_styles:
        for idx, styles in row_styles.items():
            if idx < 0:
                idx = len(data) + idx
            if idx >= len(data):
                continue
            for s in styles:
                style.append(s)
    if zebra:
        for i in range(header_rows, len(data)):
            if (i - header_rows) % 2 == 1:
                style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#FAFAF9")))
    if align:
        for col, a in align.items():
            style.append(("ALIGN", (col, 0), (col, -1), a))
    table.setStyle(TableStyle(style))
    return table


def signature_block(settings: dict, date_str: str | None = None,
                    left=None, right=None, extra_center=None) -> Table:
    """Blok tanda tangan: kiri (mengetahui) & kanan (yang menandatangani)."""
    city = f"{settings.get('desa', 'Plipir')}, {tanggal_id(date_str)}"
    left_role, left_name = left or ("Mengetahui,", settings.get("nama_ketua", ""))
    if left_role.lower().startswith("mengetahui"):
        left_role = f"{left_role}\n{settings.get('jabatan_ketua','Ketua BUMDes')}"
    else:
        left_role = f"{left_role}\n{settings.get('jabatan_ketua','Ketua BUMDes')}"
    right_role, right_name = right or ("Bendahara,", settings.get("nama_bendahara", ""))
    if not right_role.rstrip().endswith(","):
        right_role = right_role
    cells_left = [
        Paragraph(city, STY["body"]),
        Spacer(1, 18 * mm),
        Paragraph(f"<b><u>{esc(left_name)}</u></b>", STY["body"]),
        Paragraph(esc(settings.get("jabatan_ketua", "Ketua BUMDes")), STY["muted"]),
    ]
    cells_right = [
        Paragraph(esc(right_role), STY["body"]),
        Spacer(1, 18 * mm),
        Paragraph(f"<b><u>{esc(right_name)}</u></b>", STY["body"]),
        Paragraph(esc(settings.get("jabatan_bendahara", "Bendahara")), STY["muted"]),
    ]
    data = [[cells_left, "", cells_right]]
    t = Table(data, colWidths=[CONTENT_W * 0.42, CONTENT_W * 0.16, CONTENT_W * 0.42])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t


def make_doc(path: str, settings: dict, title: str, kop: bool = True, top: float | None = None):
    doc = BaseDocTemplate(
        path, pagesize=F4,
        leftMargin=MARGIN_L, rightMargin=MARGIN_R,
        topMargin=top or MARGIN_TOP, bottomMargin=MARGIN_BOTTOM,
        title=title, author=settings.get("nama_bumdes", "BUMDes"),
        subject=title, creator="Aplikasi BUMDes Banyu Bening",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="body",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)

    def _on_page(canvas, _doc):
        if kop:
            _draw_kop(canvas, settings)

    template = PageTemplate(id="main", frames=[frame], onPage=_on_page)
    doc.addPageTemplates([template])
    return doc


def page_header_flow(settings: dict, title: str, subtitle: str = "") -> list:
    return [
        Spacer(1, 2),
        Paragraph(esc(title.upper()), STY["title"]),
        Paragraph(esc(subtitle), STY["subtitle"]),
    ]
