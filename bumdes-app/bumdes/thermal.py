"""Cetak struk thermal 58mm via Windows Print Spooler (win32print + ESC/POS raw).

Struk dirender sebagai bitmap 1-bit (lebar 384 dot = 48mm) berisi teks tengah
32 karakter sehingga layout kolom kiri/kanan dan logo tetap rapi, lalu dikirim
ke printer melalui perintah ESC/POS "GS v 0" (Raster Bit Image) atau fallback
teks mentah bila mode bitmap dimatikan.
"""
from __future__ import annotations

import os
import sys
import textwrap
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import ASSETS_DIR
from .timeutil import now_str

PRINT_WIDTH_DOTS = 384  # 58mm @ 203dpi
CHARS_PER_LINE = 32

FONT_CANDIDATES = [
    "C:/Windows/Fonts/consola.ttf",
    "C:/Windows/Fonts/cour.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Menlo.ttc",
]


def _flatten_logo(path: str | Path, width: int = 62, boost: bool = True) -> Image.Image | None:
    """Logo kanan (PLN) diratakan ke latar putih + kontras dinaikkan agar
    tetap terbaca setelah konversi 1-bit (ambang 128)."""
    try:
        img = Image.open(path).convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        flat = Image.alpha_composite(bg, img).convert("L")
        ratio = width / flat.width
        flat = flat.resize((width, max(1, int(flat.height * ratio))), Image.LANCZOS)
        if boost:
            lo, hi = flat.getextrema()
            if hi > lo:
                # regangkan kontras penuh 0–255, lalu gelapkan area logo
                from PIL import ImageOps
                flat = ImageOps.autocontrast(flat, cutoff=0)
                flat = flat.point(lambda v: 0 if v < 200 else 255)
        return flat
    except Exception:
        return None


def _default_logo() -> str | None:
    """Tidak ada logo bawaan — logo wajib diunggah pengguna lewat Pengaturan."""
    return None


def _fit(text: str, maxlen: int) -> str:
    """Potong teks dengan elipsis agar tidak melewati lebar struk."""
    text = str(text or "")
    return text if len(text) <= maxlen else text[: maxlen - 1].rstrip() + "…"


def _font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


# --------------------------------------------------------------------------
# Model dokumen struk
# --------------------------------------------------------------------------
@dataclass
class ReceiptLine:
    left: str = ""
    right: str = ""
    style: str = "normal"      # normal | bold | big | small | center | separator
    center: bool = False
    right_lines: list | None = None   # daftar (teks, style) di kolom kanan (untuk 2 kolom)

    def as_text(self) -> str:
        left, right = self.left, self.right
        if right:
            space = CHARS_PER_LINE - len(left) - len(right)
            if space < 1:
                space = 1
            return f"{left}{' ' * space}{right}"
        if self.center:
            return left.center(CHARS_PER_LINE)
        return left


@dataclass
class ReceiptDoc:
    lines: list[ReceiptLine] = field(default_factory=list)
    logo: str | None = None
    logo_right: str | None = None
    footer: str = ""
    kind: str = "retail"        # retail | pln
    title: str = "Struk"

    def add(self, left="", right="", style="normal", center=False):
        if right:
            # rapatkan agar kolom kanan tidak melewati 32 karakter
            if len(left) + len(right) + 1 > CHARS_PER_LINE:
                left = left[:max(1, CHARS_PER_LINE - len(right) - 1)]
            self.lines.append(ReceiptLine(left=left, right=right, style=style, center=center))
            return self
        if len(left) > CHARS_PER_LINE:
            # teks panjang (alamat, kebijakan) dipecah per kata
            for chunk in textwrap.wrap(left, CHARS_PER_LINE) or [""]:
                self.lines.append(ReceiptLine(left=chunk, style=style, center=center))
            return self
        self.lines.append(ReceiptLine(left=left, style=style, center=center))
        return self

    def pair(self, left_lines, right_lines):
        """Dua kolom sejajar: kebijakan (kiri) ↔ TOTAL/BAYAR/KEMBALI (kanan)."""
        left = "\n".join(left_lines)
        self.lines.append(ReceiptLine(left=left, style="small", right_lines=list(right_lines)))
        return self

    def sep(self, ch="-"):
        self.lines.append(ReceiptLine(left=ch * CHARS_PER_LINE, style="separator"))
        return self

    def blank(self):
        self.lines.append(ReceiptLine(left=""))
        return self


def text_receipt(doc: ReceiptDoc) -> str:
    out = []
    for line in doc.lines:
        out.append(line.as_text())
    if doc.footer:
        out.append("")
        out.extend(textwrap.wrap(doc.footer, CHARS_PER_LINE))
    return "\n".join(out) + "\n\n\n"


def _scaled_logo(path: str | Path, width: int = 160) -> Image.Image | None:
    try:
        img = Image.open(path).convert("RGBA")
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(bg, img).convert("L")
        ratio = width / img.width
        height = max(1, int(img.height * ratio))
        img = img.resize((width, height), Image.LANCZOS)
        return img
    except Exception:
        return None


def render_receipt_image(doc: ReceiptDoc, logo_path: str | Path | None = None,
                         footer_logo: str | Path | None = None) -> Image.Image:
    """Render struk menjadi gambar 1-bit (mode '1')."""
    small = _font(19)
    normal = _font(24)
    bold = _font(24)
    big = _font(34)
    pad = 6
    parts: list[tuple[Image.Image, str]] = []

    def line_height(style):
        return {"big": 40, "small": 22}.get(style, 29)

    # hitung tinggi total
    def row_height(l):
        if l.right_lines:
            n = max(len((l.left or "").split("\n")), len(l.right_lines))
            return n * 22 + 6
        return line_height(l.style)
    heights = [row_height(l) for l in doc.lines]
    logo_top = None
    right_img = _flatten_logo(doc.logo_right, 62) if doc.logo_right else None
    # struk PLN: dua logo bersebelahan (BUMDes kiri, PLN kanan); 58 mm = 384 dot
    logo_w = 152 if doc.logo_right else 150
    logo_img = _scaled_logo(logo_path, logo_w) if logo_path else None
    logo_top = 0
    if logo_img:
        logo_top = max(logo_img.height, right_img.height if right_img else 0) + 16
    elif right_img:
        logo_top = right_img.height + 16
    flogo = _scaled_logo(footer_logo, 110) if footer_logo else None
    footer_h = 0
    if doc.footer:
        wrapped = textwrap.wrap(doc.footer, CHARS_PER_LINE)
        footer_h = 10 + len(wrapped) * 22
    if flogo:
        footer_h += flogo.height + 8
    total_h = (logo_top or 0) + sum(heights) + footer_h + 30
    canvas = Image.new("L", (PRINT_WIDTH_DOTS, total_h), 255)
    draw = ImageDraw.Draw(canvas)
    y = 8
    if logo_img or right_img:
        if logo_img and right_img:
            # dua logo bersebelahan di baris atas
            gap = 20
            block_w = logo_img.width + gap + right_img.width
            x0 = (PRINT_WIDTH_DOTS - block_w) // 2
            canvas.paste(logo_img, (x0, y + (logo_top - logo_img.height) // 2 - 4))
            canvas.paste(right_img, (x0 + logo_img.width + gap,
                                     y + (logo_top - right_img.height) // 2 - 4))
        elif logo_img:
            canvas.paste(logo_img, ((PRINT_WIDTH_DOTS - logo_img.width) // 2, y))
        elif right_img:
            canvas.paste(right_img, ((PRINT_WIDTH_DOTS - right_img.width) // 2, y))
        y += logo_top
    for line, h in zip(doc.lines, heights):
        font = {"normal": normal, "bold": bold, "big": big, "small": small,
                "center": normal, "separator": normal}.get(line.style, normal)
        if line.style == "separator":
            draw.line([(0, y + h // 2), (PRINT_WIDTH_DOTS, y + h // 2)], fill=0, width=1)
        elif line.right_lines:
            # dua kolom: kebijakan (kiri) berdampingan TOTAL/BAYAR/KEMBALI (kanan)
            left_parts = (line.left or "").split("\n")
            left_w = max([draw.textlength(p, font=small) for p in left_parts] + [0])
            col_x = pad + left_w + 10            # awal kolom kanan
            yy = y
            for part in left_parts:
                draw.text((pad, yy), part, font=small, fill=0)
                yy += 22
            ry = y
            for entry in line.right_lines:
                label, value, st_r = (entry if len(entry) == 3 else (entry[0], "", "small"))
                f_l = bold if st_r == "bold" else small
                f_r = bold if st_r == "bold" else small
                vw = draw.textlength(value, font=f_r)
                vx = max(col_x, PRINT_WIDTH_DOTS - pad - vw)
                lw = draw.textlength(label, font=f_l) if label else 0
                lx = vx - 9 - lw
                if label and lx < col_x:
                    # tidak muat sebaris: label di atas, nominal di bawah (rata kanan)
                    draw.text((col_x, ry), label, font=f_l, fill=0)
                    draw.text((PRINT_WIDTH_DOTS - pad - vw, ry + 13), value, font=f_r, fill=0)
                    ry += 13
                else:
                    draw.text((vx, ry), value, font=f_r, fill=0)
                    if label:
                        draw.text((lx, ry), label, font=f_l, fill=0)
                ry += 25
        elif line.right:
            tw = draw.textlength(line.left, font=font)
            draw.text((pad, y), line.left, font=font, fill=0)
            rw = draw.textlength(line.right, font=font)
            draw.text((PRINT_WIDTH_DOTS - pad - rw, y), line.right, font=font, fill=0)
        elif line.center or line.style in ("center", "big"):
            tw = draw.textlength(line.left, font=font)
            draw.text(((PRINT_WIDTH_DOTS - tw) / 2, y), line.left, font=font, fill=0)
        else:
            draw.text((pad, y), line.left, font=font, fill=0)
        y += h
    if doc.footer:
        y += 4
        for part in textwrap.wrap(doc.footer, CHARS_PER_LINE):
            tw = draw.textlength(part, font=small)
            draw.text(((PRINT_WIDTH_DOTS - tw) / 2, y), part, font=small, fill=0)
            y += 22
    if flogo:
        canvas.paste(flogo, ((PRINT_WIDTH_DOTS - flogo.width) // 2, y))
    return canvas.convert("1", dither=Image.Dither.NONE)


def image_to_escpos(img: Image.Image) -> bytes:
    """Konversi gambar ke perintah ESC/POS raster bit image (GS v 0)."""
    img = img.convert("1")
    width = img.width
    width_bytes = (width + 7) // 8
    height = img.height
    px = img.load()
    payload = bytearray()
    for y in range(height):
        for bx in range(width_bytes):
            byte = 0
            for bit in range(8):
                x = bx * 8 + bit
                if x < width and px[x, y] == 0:
                    byte |= 1 << (7 - bit)
            payload.append(byte)
    header = bytes([0x1D, 0x76, 0x30, 0x00, width_bytes & 0xFF,
                    (width_bytes >> 8) & 0xFF, height & 0xFF, (height >> 8) & 0xFF])
    data = bytes(b"\x1b@") + header + bytes(payload)
    data += b"\n\n\n\n"
    data += bytes(b"\x1d\x56\x01")  # potong kertas parsial
    return data


def text_to_escpos(text: str) -> bytes:
    # CP437 sesuai driver thermal
    body = text.encode("cp437", errors="replace")
    return b"\x1b@" + body + b"\x1d\x56\x01"


# --------------------------------------------------------------------------
# Antrean & pengiriman ke spooler
# --------------------------------------------------------------------------
def list_printers() -> list[dict]:
    printers = []
    try:
        import win32print  # type: ignore
        default = win32print.GetDefaultPrinter()
        for p in win32print.EnumPrinters(
                win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS, None, 2):
            printers.append({"name": p["pPrinterName"], "driver": p.get("pDriverName", ""),
                             "port": p.get("pPortName", ""), "default": p["pPrinterName"] == default})
    except Exception:
        printers = []
    if not printers:
        # fallback simulasi (Linux/macOS/dev): printer virtual
        printers = [{"name": "RongTa 58mm (Virtual)", "driver": "RongTaDriverInstall V2.64",
                     "port": "USB001", "default": True, "virtual": True}]
    return printers


def send_raw(printer_name: str, data: bytes) -> dict:
    """Kirim byte raw ke printer via Windows spooler atau simpan ke file (mode dev)."""
    if sys.platform.startswith("win"):
        try:
            import win32print  # type: ignore
            name = printer_name or win32print.GetDefaultPrinter()
            handle = win32print.OpenPrinter(name)
            try:
                job = win32print.StartDocPrinter(handle, 1, ("Struk BUMDes", None, "RAW"))
                win32print.StartPagePrinter(handle)
                win32print.WritePrinter(handle, data)
                win32print.EndPagePrinter(handle)
                win32print.EndDocPrinter(handle)
            finally:
                win32print.ClosePrinter(handle)
            return {"ok": True, "mode": "win32print", "printer": name, "bytes": len(data)}
        except Exception as exc:
            raise RuntimeError(f"Gagal mengirim ke printer: {exc}") from exc
    # mode dev / non-Windows: simpan ke file agar bisa diverifikasi
    out_dir = Path(os.environ.get("BUMDES_SPOOL_DIR", ASSETS_DIR.parent / "data" / "spool"))
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    raw_file = out_dir / f"struk-{stamp}.bin"
    raw_file.write_bytes(data)
    return {"ok": True, "mode": "file", "printer": printer_name or "Virtual",
            "bytes": len(data), "file": str(raw_file)}


def build_retail_receipt(settings: dict, sale: dict, items: list[dict],
                         logo_path: str | None = None, pln_logo: str | None = None) -> ReceiptDoc:
    """Struk thermal 58mm penjualan retail & jasa."""
    from .money import fmt_rp
    from .timeutil import fmt_dt_id, hari_tanggal, parse_dt

    doc = ReceiptDoc(kind="retail", title=f"Struk {sale['number']}")
    doc.logo = (logo_path or _default_logo()) if settings.get("show_logo_struk", 1) else None
    doc.add(settings.get("nama_bumdes", "BUMDes Banyu Bening"), style="big", center=True)
    doc.add(settings.get("alamat_bumdes", ""), style="small", center=True)
    doc.add(f"Telp. {settings.get('telp_bumdes','')}", style="small", center=True)
    doc.sep("=")
    dt = parse_dt(sale.get("date"))
    doc.add("No. Nota", sale["number"], style="small")
    doc.add("Kasir", (sale.get("cashier") or "-")[:21], style="small")
    doc.add("Pelanggan", _fit(sale.get("customer_name") or "Umum", 21), style="small")
    doc.add("Hari/Tanggal", dt.strftime("%d/%m/%Y"), style="small")
    doc.add("Pukul", dt.strftime("%H:%M:%S"), style="small")
    if sale.get("off_hours"):
        doc.add("* LUAR JAM OPERASIONAL *", style="small", center=True)
    doc.sep()
    for item in items:
        name = item["name"]
        for chunk in textwrap.wrap(name, CHARS_PER_LINE):
            doc.add(chunk, style="small")
        qty = item["qty"]
        qty_txt = f"{qty:g}" if qty != int(qty) else f"{int(qty)}"
        price_txt = f"{fmt_rp(item['price'])} x {qty_txt} {item.get('unit_label') or ''}".strip()
        doc.add(price_txt, fmt_rp(item["subtotal"]), style="small")
    doc.sep()
    if sale.get("discount"):
        doc.add("Diskon", f"-{fmt_rp(sale['discount'])}")
    if sale.get("rounding"):
        doc.add("Pembulatan", fmt_rp(sale["rounding"]))
    pay_label = {"tunai": "TUNAI", "qris": "QRIS", "bon": "BON"}.get(sale["payment"], sale["payment"].upper())
    # kolom kiri (kebijakan retur) & kanan (TOTAL/BAYAR/KEMBALI) sesuai blueprint
    kebijakan = [ln.strip() for ln in (settings.get("kebijakan_retur") or "").split("\n") if ln.strip()]
    kebijakan = [c for ln in kebijakan for c in textwrap.wrap(ln, 15)]
    right = [("TOTAL", fmt_rp(sale["total"]), "bold")]
    if sale["payment"] == "tunai":
        right.append(("BAYAR", fmt_rp(sale.get("paid") or sale["total"]), "small"))
        right.append(("KEMBALI", fmt_rp(sale.get("change") or 0), "small"))
    else:
        paid = fmt_rp(sale.get("paid") or sale["total"])
        right.append((pay_label, paid, "small"))
    doc.pair(kebijakan or [""], right)
    doc.sep()
    doc.add("Terima kasih", "", style="small", center=True)
    doc.footer = settings.get("footer_struk", "")
    return doc


def build_pln_receipt(settings: dict, sale: dict, item: dict,
                      logo_path: str | None = None, pln_logo: str | None = None) -> ReceiptDoc:
    """Struk loket listrik PLN 58mm."""
    from .money import fmt_rp
    from .timeutil import fmt_dt_id, parse_dt

    from .money import as_dict
    calc = as_dict(item.get("meta"))
    meta = calc
    doc = ReceiptDoc(kind="pln", title=f"Struk PLN {sale['number']}")
    doc.logo = (logo_path or _default_logo()) if settings.get("show_logo_struk", 1) else None
    pln_p = pln_logo or settings.get("logo_pln_path") or None
    if pln_p and not os.path.exists(pln_p):
        pln_p = None
    doc.logo_right = pln_p if settings.get("show_logo_pln_struk", 1) else None
    # alamat & telp dipindah ke kanan logo mengikuti blueprint
    logo_top_height = 62
    doc.add(settings.get("nama_bumdes", "BUMDes Banyu Bening"), style="bold", center=True)
    doc.add(settings.get("alamat_bumdes", ""), style="small", center=True)
    doc.add(f"Telp. {settings.get('telp_bumdes','')}", style="small", center=True)
    doc.sep("=")
    doc.add("STRUK PEMBAYARAN", style="bold", center=True)
    doc.add("TAGIHAN LISTRIK", style="bold", center=True)
    doc.sep("=")
    rows = [
        ("IDPEL", meta.get("idpel", "")),
        ("NAMA", (meta.get("name") or "")[:20]),
        ("TRF/DAYA", f"{meta.get('tarif','')} / {meta.get('daya','')}"),
        ("TAGIHAN", fmt_rp(calc.get("tagihan", 0))),
        ("PEMAKAIAN", f"{str(meta.get('pemakaian','-')).replace(' kWh','')} kWh"),
        ("BL/TH", meta.get("blth") or parse_dt(sale.get("date")).strftime("%m/%Y")),
        ("ADM BANK", fmt_rp(calc.get("admin", 0))),
        ("BIAYA LYN", fmt_rp(calc.get("layanan", 0))),
    ]
    if calc.get("denda"):
        rows.append(("DENDA", fmt_rp(calc["denda"])))
    doc.sep()
    for label, value in rows:
        doc.add(label, value, style="small")
    doc.sep()
    doc.add("TOTAL BAYAR", fmt_rp(calc.get("total", sale["total"])), style="bold")
    doc.add("Pembulatan", fmt_rp(calc.get("selisih", 0)), style="small")
    doc.sep()
    dt = parse_dt(sale.get("date"))
    doc.add("No. Nota", sale["number"], style="small")
    doc.add("Tanggal", dt.strftime("%d/%m/%Y"), style="small")
    doc.add("Pukul", dt.strftime("%H:%M:%S"), style="small")
    doc.add("Kasir", sale.get("cashier") or "-", style="small")
    doc.blank()
    doc.add("Bukti pembayaran sah", style="small", center=True)
    doc.footer = settings.get("footer_struk_pln", "")
    return doc


def queue_job(db, kind: str, title: str, content: str, printer: str,
              status: str = "PENDING", error: str = "", user_id: int | None = None) -> int:
    cur = db.execute(
        "INSERT INTO printer_jobs(created_at,kind,title,content,status,error,printer,user_id) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (now_str(), kind, title, content, status, error, printer, user_id),
    )
    db.commit()
    return cur.lastrowid
