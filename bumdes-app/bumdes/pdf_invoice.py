"""Invoice Pemdes PDF ukuran F4 (215 x 330 mm)."""
from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

from .money import terbilang
from .pdf_base import (ACCENT, ACCENT_SOFT, CONTENT_W, FONT, FONT_B, HEAD_BG, INK, LINE, MUTED,
                       P, STY, build_table, esc, make_doc, n, rp, tanggal_id, tanggal_short)
from .timeutil import now_str

STATUS_STYLE = {
    "paid": ("PAID", colors.HexColor("#065F46"), colors.HexColor("#D1FAE5")),
    "unpaid": ("UNPAID", colors.HexColor("#991B1B"), colors.HexColor("#FEE2E2")),
    "partial": ("PARTIALLY PAID", colors.HexColor("#92400E"), colors.HexColor("#FEF3C7")),
    "void": ("VOID", colors.HexColor("#374151"), colors.HexColor("#E5E7EB")),
}
_STATUS_COLORS = {k: (v[1], v[2]) for k, v in STATUS_STYLE.items()}


def status_label(status: str) -> str:
    return STATUS_STYLE.get(status, (status, INK, SOFT := colors.HexColor("#F3F4F6")))[0]


def pdf_invoice(db, settings, path, invoice):
    title = "INVOICE"
    doc = make_doc(path, settings, title)
    from .pdf_base import NumberedCanvas, _draw_kop
    from reportlab.platypus import Frame, PageTemplate
    from .pdf_base import MARGIN_BOTTOM, MARGIN_TOP

    def on_page(canvas, doc_):
        _draw_kop(canvas, settings)

    invoice = dict(invoice)
    story = [Spacer(1, 1)]
    status_code = invoice.get("status", "unpaid")
    label = status_label(status_code)
    fg, bg = _STATUS_COLORS.get(status_code, (INK, colors.HexColor("#F3F4F6")))
    status_para = Paragraph(
        f"<font color='#{fg.hexval()[2:]}'><b>{label}</b></font>", STY["body"])
    title_cell = [
        Paragraph(f"<font size=16><b>{esc(invoice.get('title') or 'INVOICE')}</b></font>", STY["body"]),
        Spacer(1, 1.5 * mm),
        Paragraph(f"<font size=8 color='#6B7280'>No. {esc(invoice.get('number',''))}</font>", STY["body"]),
        Spacer(1, 3 * mm),
        Paragraph(f"Referensi: {esc(invoice.get('meta', {}).get('reference') or invoice.get('number',''))}",
                  STY["small"]),
        Paragraph(f"Tanggal: {tanggal_id(invoice.get('date'))}", STY["small"]),
        Paragraph(f"Tgl. Jatuh Tempo: {tanggal_id(invoice.get('due_date'))}", STY["small"]),
    ]
    badge = Table([[status_para]], colWidths=[42 * mm])
    badge.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg),
                               ("BOX", (0, 0), (-1, -1), 0.6, fg),
                               ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                               ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    head = Table([[title_cell, ""]], colWidths=[CONTENT_W * 0.62, CONTENT_W * 0.38])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(head)
    story.append(Spacer(1, 2 * mm))
    story.append(Table([["", badge]], colWidths=[CONTENT_W * 0.58, CONTENT_W * 0.42],
                       style=TableStyle([("ALIGN", (1, 0), (1, 0), "RIGHT"),
                                         ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                         ("RIGHTPADDING", (0, 0), (-1, -1), 0)])))
    story.append(Spacer(1, 6 * mm))

    # Blok TAGIHAN UNTUK
    recipient_block = [
        Paragraph("<font size=8 color='#6B7280'><b>TAGIHAN UNTUK:</b></font>", STY["body"]),
        Spacer(1, 1.5 * mm),
        Paragraph(f"<b>{esc(invoice.get('recipient'))}</b>", STY["body"]),
        Paragraph(f"UP: {esc(invoice.get('up') or '-')}", STY["small"]),
        Paragraph(f"Alamat: {esc(invoice.get('address') or '-')}", STY["small"]),
    ]
    payment_block = [
        Paragraph("<font size=8 color='#6B7280'><b>PEMBAYARAN KE:</b></font>", STY["body"]),
        Spacer(1, 1.5 * mm),
        Paragraph(esc(settings.get("invoice_rekening", "")).replace("\n", "<br/>"), STY["small"]),
    ]
    blk = Table([[recipient_block, payment_block]], colWidths=[CONTENT_W * 0.5, CONTENT_W * 0.5])
    blk.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                             ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F9FAFB")),
                             ("BOX", (0, 0), (-1, -1), 0.5, LINE),
                             ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                             ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.append(blk)
    story.append(Spacer(1, 6 * mm))

    # Tabel item (tanpa kolom Diskon & Tax)
    data = [["NO", "KODE", "NAMA BARANG / JENIS TRANSAKSI", "QTY",
             "HARGA SATUAN", "TOTAL"]]
    total = 0
    for i, item in enumerate(invoice.get("items") or [], start=1):
        qty = float(item.get("qty") or 1)
        qty_txt = f"{qty:g}" if qty != int(qty) else f"{int(qty)}"
        price = int(item.get("price") or 0)
        subtotal = int(item.get("total") or 0)
        total += subtotal
        data.append([str(i), item.get("code") or "-", item.get("name") or "-", qty_txt,
                     n(price), n(subtotal)])
    if not invoice.get("items"):
        data.append(["", "", "(tidak ada item)", "", "", ""])
    table = build_table(data, [9, 30, 89, 13, 30, 31], font_size=7.4, align={0: "CENTER", 3: "CENTER",
                         4: "RIGHT", 5: "RIGHT"}, cell_padding=5)
    story.append(table)
    story.append(Spacer(1, 4 * mm))

    # Ringkasan
    total_inv = int(invoice.get("total") or total)
    paid_total = int(invoice.get("paid_total") or 0)
    balance = max(0, total_inv - paid_total)
    summary = [["Subtotal", rp(total)], ["Total", rp(total_inv)],
               ["Total Terbayar", rp(paid_total)], ["Sisa Tagihan", rp(balance)]]
    summ_rows = []
    for label_s, value in summary:
        bold = label_s in ("Total", "Sisa Tagihan")
        summ_rows.append([Paragraph(f"<b>{label_s}</b>" if bold else label_s, STY["body"]),
                          Paragraph(f"<b>{value}</b>" if bold else value, STY["right"])])
    summ = Table(summ_rows, colWidths=[CONTENT_W * 0.32, CONTENT_W * 0.24])
    summ.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEABOVE", (0, 1), (-1, 1), 0.6, LINE),
        ("LINEABOVE", (0, 3), (-1, 3), 0.6, LINE),
        ("BACKGROUND", (0, 1), (-1, 1), ACCENT_SOFT),
        ("BACKGROUND", (0, 3), (-1, 3), ACCENT_SOFT),
    ]))
    terbilang_row = Table([[Paragraph(f"Terbilang: <i>{esc(terbilang(total_inv))}</i>", STY["small"]), ""]],
                          colWidths=[CONTENT_W * 0.44, CONTENT_W * 0.56])
    terbilang_row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                       ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    summary_wrap = Table([[terbilang_row, summ]], colWidths=[CONTENT_W * 0.44, CONTENT_W * 0.56])
    summary_wrap.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                      ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(summary_wrap)
    story.append(Spacer(1, 6 * mm))

    notes = invoice.get("notes") or settings.get("invoice_notes", "")
    if notes:
        story.append(P("<b>Keterangan:</b>", "small"))
        story.append(P(esc(notes), "small"))
        story.append(Spacer(1, 3 * mm))
    terms = invoice.get("terms") or settings.get("invoice_terms", "")
    if terms:
        story.append(P("<b>Syarat & Ketentuan:</b>", "small"))
        for line in terms.split("\n"):
            story.append(P(esc(line), "small"))
    story.append(Spacer(1, 10 * mm))

    # Tanda tangan & stempel
    city = f"{settings.get('desa', 'Plipir')}, {tanggal_id(invoice.get('date'))}"
    signer = invoice.get("signed_by") or settings.get("nama_bendahara", "")
    signer_role = invoice.get("meta", {}).get("signer_role") or "Bendahara"
    sign_block = Table([[
        "",
        [Paragraph(city, STY["body"]),
         Paragraph(esc(f"{signer_role} BUMDes,"), STY["body"]),
         Spacer(1, 18 * mm),
         Paragraph(f"<b><u>{esc(signer)}</u></b>", STY["body"]),
         Paragraph(esc(settings.get("jabatan_bendahara", "")) if signer_role.lower() == "bendahara"
                   else "", STY["muted"])],
    ]], colWidths=[CONTENT_W * 0.45, CONTENT_W * 0.55])
    sign_block.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                    ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(sign_block)
    story.append(Spacer(1, 3 * mm))
    story.append(P("Dokumen ini dicetak otomatis dan sah tanpa tanda tangan basah.", "muted"))

    doc.addPageTemplates([PageTemplate(id="main", onPage=on_page, frames=[
        Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, leftPadding=0,
              rightPadding=0, topPadding=0, bottomPadding=0)])])
    doc.build(story, canvasmaker=NumberedCanvas.make(settings, f"Invoice {invoice.get('number','')}"))
    return doc.filename


from reportlab.platypus import Frame, PageTemplate  # noqa: E402
