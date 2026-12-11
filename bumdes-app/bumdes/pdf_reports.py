"""Generator PDF laporan keuangan F4 (215 x 330 mm)."""
from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, Spacer, Table, TableStyle

from . import ledger
from .pdf_base import (ACCENT, ACCENT_SOFT, CONTENT_W, FONT, FONT_B, HEAD_BG, INK, LINE, MUTED, STY,
                       MARGIN_BOTTOM, MARGIN_TOP, PAGE_H, PAGE_W, P, STY, build_table, esc,
                       make_doc, n, rp, signature_block, tanggal_id, tanggal_short)
from .timeutil import BULAN, now_str, parse_dt, period_label

RIGHT = "RIGHT"
LEFT = "LEFT"
CENTER = "CENTER"


def _period_line(date_from: str, date_to: str) -> str:
    return f"Periode: {tanggal_id(date_from)} s/d {tanggal_id(date_to)}"


def _money(value) -> str:
    return n(value)


def _make_pdf(path, settings, title, subtitle, date_from=None, date_to=None):
    doc = make_doc(path, settings, title)
    story = []
    return doc, story


def _finish_pdf(doc, story, settings, title, kop_needed=True, canvas_title=""):
    """Bangun PDF dengan kop pada setiap halaman."""
    from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate
    from .pdf_base import NumberedCanvas, PAGE_W, PAGE_H, MARGIN_L, MARGIN_R
    from .pdf_base import _draw_kop

    def on_page(canvas, doc_):
        if kop_needed:
            _draw_kop(canvas, settings)

    frames = doc.pageTemplates[0].frames if doc.pageTemplates else [
        Frame(MARGIN_L, MARGIN_BOTTOM, CONTENT_W, PAGE_H - MARGIN_TOP - MARGIN_BOTTOM,
              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)]
    doc.addPageTemplates([PageTemplate(id="main", frames=frames, onPage=on_page)])
    doc.build(story, canvasmaker=NumberedCanvas.make(settings, canvas_title or title))
    return doc.filename


# --------------------------------------------------------------------------
# Jurnal Umum
# --------------------------------------------------------------------------
def pdf_jurnal(db, settings, path, date_from, date_to, source_filter=None):
    sql = ("SELECT j.*, jl.account_code, jl.memo, jl.debit, jl.credit, a.name AS account_name "
           "FROM journals j JOIN journal_lines jl ON jl.journal_id=j.id "
           "LEFT JOIN accounts a ON a.code=jl.account_code "
           "WHERE j.biz_date BETWEEN ? AND ?")
    params = [date_from, date_to]
    if source_filter:
        sql += " AND j.source IN (" + ",".join("?" * len(source_filter)) + ")"
        params += list(source_filter)
    sql += " ORDER BY j.biz_date, j.id, jl.id"
    rows = db.query(sql, params)
    title = "JURNAL UMUM"
    doc = make_doc(path, settings, title)
    story = [Spacer(1, 2), P(title, "title"), P(_period_line(date_from, date_to), "subtitle")]
    data = [["TGL", "NO. BUKTI", "KODE", "KETERANGAN / AKUN", "DEBIT (Rp)", "KREDIT (Rp)"]]
    styles = {}
    total_d = total_k = 0
    current_j = None
    for r in rows:
        is_new = r["id"] != current_j
        current_j = r["id"]
        date_txt = tanggal_short(r["biz_date"]) if is_new else ""
        number = r["number"] if is_new else ""
        name = r["account_name"] or r["account_code"]
        debit = int(r["debit"] or 0)
        credit = int(r["credit"] or 0)
        total_d += debit
        total_k += credit
        data.append([date_txt, number, r["account_code"], name, _money(debit) if debit else "",
                     _money(credit) if credit else ""])
        styles[len(data) - 1] = [("TEXTCOLOR", (0, len(data) - 1), (-1, len(data) - 1), INK)]
        if r["description"] and is_new:
            data.append(["", "", "", Paragraph(f"<i>{esc(r['description'])}</i>", STY["small"]), "", ""])
            styles[len(data) - 1] = [("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), ACCENT_SOFT),
                                     ("SPAN", (3, len(data) - 1), (5, len(data) - 1))]
    data.append(["", "", "", "JUMLAH", _money(total_d), _money(total_k)])
    styles[len(data) - 1] = [("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), ACCENT_SOFT),
                             ("FONTNAME", (3, len(data) - 1), (-1, len(data) - 1), FONT_B),
                             ("LINEABOVE", (3, len(data) - 1), (-1, len(data) - 1), 0.8, HEAD_BG)]
    table = build_table(data, [17, 25, 13, 75, 22, 22], header_rows=1, row_styles=styles,
                        font_size=7.4, align={0: CENTER, 2: CENTER, 4: RIGHT, 5: RIGHT}, cell_padding=2.4)
    story.append(table)
    if not rows:
        story.append(P("Tidak ada jurnal pada periode ini.", "muted"))
    story.append(Spacer(1, 6 * mm))
    story.append(P(f"<b>Total Debit:</b> {rp(total_d)}   •   <b>Total Kredit:</b> {rp(total_k)}   •   "
                   f"{'SEIMBANG ✓' if total_d == total_k else 'TIDAK SEIMBANG ✗'}", "small"))
    story += [Spacer(1, 8 * mm), signature_block(settings, date_to)]
    doc.story = story
    # Story harus ditetapkan sebelum build
    doc.build_story = story
    return _build(doc, story, settings, title)


def _build(doc, story, settings, title):
    from .pdf_base import NumberedCanvas, MARGIN_BOTTOM as MB, MARGIN_TOP as MT, CONTENT_W as CW
    from reportlab.platypus import Frame, PageTemplate
    from .pdf_base import _draw_kop

    def on_page(canvas, doc_):
        _draw_kop(canvas, settings)

    doc.addPageTemplates([PageTemplate(id="main", onPage=on_page, frames=[
        Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, leftPadding=0,
              rightPadding=0, topPadding=0, bottomPadding=0)])])
    doc.build(story, canvasmaker=NumberedCanvas.make(settings, title))
    return doc.filename


# --------------------------------------------------------------------------
# Buku Besar
# --------------------------------------------------------------------------
def pdf_buku_besar(db, settings, path, account_code, date_from, date_to):
    from .ledger import ledger_entries
    data_info = ledger_entries(db, account_code, date_from, date_to)
    acc = data_info["account"] or {"name": account_code, "code": account_code}
    title = "BUKU BESAR"
    doc = make_doc(path, settings, title)
    story = [Spacer(1, 2), P(title, "title"),
             P(f"Akun: {acc['code']} — {acc['name']}", "subtitle"),
             P(_period_line(date_from, date_to), "subtitle")]
    data = [["TANGGAL", "NO. BUKTI", "KETERANGAN", "DEBIT", "KREDIT", "SALDO"]]
    data.append(["", "", "Saldo Awal", "", "", _money(data_info["opening"])])
    for r in data_info["rows"]:
        data.append([tanggal_short(r["biz_date"]), r["number"] or "", r["description"] or "",
                     _money(r["debit"]) if r["debit"] else "",
                     _money(r["credit"]) if r["credit"] else "", _money(r["balance"])])
    data.append(["", "", "SALDO AKHIR", "", "", _money(data_info["closing"])])
    styles = {len(data) - 1: [("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), ACCENT_SOFT),
                              ("FONTNAME", (0, len(data) - 1), (-1, len(data) - 1), FONT_B)]}
    story.append(build_table(data, [18, 28, 76, 21, 21, 23], row_styles=styles, font_size=7.6,
                             align={0: CENTER, 3: RIGHT, 4: RIGHT, 5: RIGHT}))
    story += [Spacer(1, 8 * mm), signature_block(settings, date_to)]
    return _build(doc, story, settings, title)


# --------------------------------------------------------------------------
# Neraca Saldo
# --------------------------------------------------------------------------
def pdf_neraca_saldo(db, settings, path, date_from, date_to):
    tb = ledger.trial_balance(db, date_from, date_to)
    title = "NERACA SALDO"
    doc = make_doc(path, settings, title)
    story = [Spacer(1, 2), P(title, "title"), P(_period_line(date_from, date_to), "subtitle")]
    data = [["KODE", "NAMA AKUN", "DEBIT (Rp)", "KREDIT (Rp)"]]
    for r in tb["rows"]:
        if not r["debit"] and not r["credit"]:
            continue
        data.append([r["code"], r["name"], _money(r["debit"]) if r["debit"] else "",
                     _money(r["credit"]) if r["credit"] else ""])
    data.append(["", "JUMLAH", _money(tb["total_debit"]), _money(tb["total_credit"])])
    styles = {len(data) - 1: [("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), ACCENT_SOFT),
                              ("FONTNAME", (0, len(data) - 1), (-1, len(data) - 1), FONT_B)]}
    story.append(build_table(data, [18, 100, 26, 26], row_styles=styles, font_size=7.8,
                             align={0: CENTER, 2: RIGHT, 3: RIGHT}))
    story.append(Spacer(1, 5 * mm))
    ok = tb["total_debit"] == tb["total_credit"]
    story.append(Paragraph(f"Status keseimbangan: <b>{'SEIMBANG' if ok else 'TIDAK SEIMBANG'}</b> "
                   f"(selisih {rp(tb['total_debit'] - tb['total_credit'])})", STY["small"]))
    story += [Spacer(1, 8 * mm), signature_block(settings, date_to)]
    return _build(doc, story, settings, title)


# --------------------------------------------------------------------------
# Laba Rugi
# --------------------------------------------------------------------------
def pdf_laba_rugi(db, settings, path, date_from, date_to):
    inc = ledger.income_statement(db, date_from, date_to)
    title = "LAPORAN LABA RUGI"
    doc = make_doc(path, settings, title)
    story = [Spacer(1, 2), P(title, "title"), P(_period_line(date_from, date_to), "subtitle")]

    def section(label, rows, total_label, total, level=1):
        data = [[Paragraph(f"<b>{esc(label).upper()}</b>", STY["section"]), ""]]
        for r in rows:
            if r["amount"]:
                data.append([Paragraph(esc(r["name"]), STY["body"]), Paragraph(_money(r["amount"]), STY["right"])])
        data.append([Paragraph(f"<b>{esc(total_label)}</b>", STY["body"]),
                     Paragraph(f"<b>{_money(total)}</b>", STY["right"])])
        t = Table(data, colWidths=[CONTENT_W * 0.72, CONTENT_W * 0.28])
        t.setStyle(TableStyle([
            ("LINEBELOW", (0, 0), (-1, 0), 0.6, LINE),
            ("LINEABOVE", (0, len(data) - 1), (-1, len(data) - 1), 0.6, HEAD_BG),
            ("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), ACCENT_SOFT),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.extend([t, Spacer(1, 3 * mm)])

    pendapatan_rows = [{"name": r["name"], "amount": r["amount"]} for r in inc["pendapatan"] if not r["contra"]]
    if inc["total_kontra"]:
        pendapatan_rows.append({"name": "Diskon & Retur Penjualan", "amount": inc["total_kontra"]})
    section("Pendapatan", pendapatan_rows, "Total Pendapatan", inc["total_pendapatan"])
    section("Harga Pokok Penjualan (HPP)", inc["hpp"], "Total HPP", inc["total_hpp"])
    t = Table([[Paragraph("<b>LABA KOTOR</b>", STY["body"]), Paragraph(f"<b>{_money(inc['laba_kotor'])}</b>", STY["right"])]],
              colWidths=[CONTENT_W * 0.72, CONTENT_W * 0.28])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), ACCENT), ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
                           ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), HEAD_BG), ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    # gunakan paragraph putih
    t = Table([[Paragraph("<font color='white'><b>LABA KOTOR</b></font>", STY["body"]),
                Paragraph(f"<font color='white'><b>{_money(inc['laba_kotor'])}</b></font>", STY["right"])]],
              colWidths=[CONTENT_W * 0.72, CONTENT_W * 0.28])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), HEAD_BG), ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    story.extend([t, Spacer(1, 4 * mm)])
    section("Beban Operasional", [b for b in inc["beban"] if b["category"] == "operasional"],
            "Total Beban Operasional", inc["total_beban_operasional"])
    section("Beban Non-Operasional", inc["beban_non_operasional"],
            "Total Beban Non-Operasional", inc["total_beban_non_operasional"])
    final = Table([[Paragraph("<font color='white'><b>LABA / RUGI BERSIH</b></font>", STY["body"]),
                    Paragraph(f"<font color='white'><b>{_money(inc['laba_bersih'])}</b></font>", STY["right"])]],
                  colWidths=[CONTENT_W * 0.72, CONTENT_W * 0.28])
    final.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), HEAD_BG),
                               ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                               ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story += [final, Spacer(1, 4 * mm)]
    from .money import terbilang
    story.append(Paragraph(f"Laba bersih: <i>{esc(terbilang(inc['laba_bersih']))}</i>", STY["small"]))
    story += [Spacer(1, 6 * mm), signature_block(settings, date_to)]
    return _build(doc, story, settings, title)


# --------------------------------------------------------------------------
# Neraca
# --------------------------------------------------------------------------
def pdf_neraca(db, settings, path, date_to):
    bs = ledger.balance_sheet(db, date_to)
    title = "NERACA (LAPORAN POSISI KEUANGAN)"
    doc = make_doc(path, settings, title)
    story = [Spacer(1, 2), P(title, "title"), P(f"Per {tanggal_id(date_to)}", "subtitle")]

    def block(rows, total_label, total):
        data = [[Paragraph(f"<b>{esc(total_label)}</b>", STY["section"]), ""]]
        for r in rows:
            data.append([Paragraph(esc(r["name"]), STY["small"]), Paragraph(_money(r["amount"]), STY["right"])])
        data.append([Paragraph(f"<b>{esc(total_label)}</b>", STY["small"]),
                     Paragraph(f"<b>{_money(total)}</b>", STY["right"])])
        t = Table(data, colWidths=[CONTENT_W * 0.36, CONTENT_W * 0.14])
        t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.6, LINE),
                               ("LINEABOVE", (0, len(data) - 1), (-1, len(data) - 1), 0.6, HEAD_BG),
                               ("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), ACCENT_SOFT),
                               ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                               ("SPAN", (0, 0), (-1, 0)),
                               ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
        return t

    aset_t = block(bs["aset"], "ASET", bs["total_aset"])
    pasiva_data = [[Paragraph("<b>KEWAJIBAN</b>", STY["section"]), ""]]
    for r in bs["kewajiban"]:
        pasiva_data.append([Paragraph(esc(r["name"]), STY["small"]), Paragraph(_money(r["amount"]), STY["right"])])
    pasiva_data.append([Paragraph("<b>Total Kewajiban</b>", STY["small"]),
                        Paragraph(f"<b>{_money(bs['total_kewajiban'])}</b>", STY["right"])])
    pasiva_data.append([Paragraph("<b>EKUITAS</b>", STY["section"]), ""])
    for r in bs["ekuitas"]:
        pasiva_data.append([Paragraph(esc(r["name"]), STY["small"]), Paragraph(_money(r["amount"]), STY["right"])])
    pasiva_data.append([Paragraph("<b>Total Ekuitas</b>", STY["small"]),
                        Paragraph(f"<b>{_money(bs['total_ekuitas'])}</b>", STY["right"])])
    pasiva_data.append([Paragraph("<b>TOTAL KEWAJIBAN + EKUITAS</b>", STY["small"]),
                        Paragraph(f"<b>{_money(bs['total_pasiva'])}</b>", STY["right"])])
    pasiva = Table(pasiva_data, colWidths=[CONTENT_W * 0.36, CONTENT_W * 0.14])
    pasiva.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.6, LINE),
                                ("LINEBELOW", (0, 6), (-1, 6), 0.4, LINE),
                                ("LINEABOVE", (0, len(pasiva_data) - 1), (-1, len(pasiva_data) - 1), 0.8, HEAD_BG),
                                ("BACKGROUND", (0, len(pasiva_data) - 1), (-1, len(pasiva_data) - 1), ACCENT_SOFT),
                                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                                ("SPAN", (0, 0), (-1, 0)),
                                ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    outer = Table([[aset_t, "", pasiva]], colWidths=[CONTENT_W * 0.5, CONTENT_W * 0.0, CONTENT_W * 0.5])
    outer.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (0, 0), 8)]))
    story.append(outer)
    story.append(Spacer(1, 6 * mm))
    status = "SEIMBANG" if bs["balance_ok"] else f"SELISIH {rp(bs['selisih'])}"
    story.append(Paragraph(f"Status keseimbangan neraca: <b>{status}</b>", STY["small"]))
    story += [Spacer(1, 8 * mm), signature_block(settings, date_to)]
    return _build(doc, story, settings, title)


# --------------------------------------------------------------------------
# Perubahan Ekuitas
# --------------------------------------------------------------------------
def pdf_ekuitas(db, settings, path, date_from, date_to):
    eq = ledger.equity_statement(db, date_from, date_to)
    title = "LAPORAN PERUBAHAN EKUITAS"
    doc = make_doc(path, settings, title)
    story = [Spacer(1, 2), P(title, "title"), P(_period_line(date_from, date_to), "subtitle")]
    data = [["KOMPONEN EKUITAS", "SALDO AWAL", "PENAMBAHAN", "PENGURANGAN", "SALDO AKHIR"]]
    for r in eq["rows"]:
        data.append([r["name"], _money(r["opening"]), _money(r["add"]), _money(r["reduce"]), _money(r["closing"])])
    data.append(["Laba / Rugi Periode Berjalan", "", _money(eq["laba_berjalan"]), "", _money(eq["laba_berjalan"])])
    data.append(["TOTAL EKUITAS", _money(eq["total_opening"]), _money(eq["total_add"] + eq["laba_berjalan"]),
                 _money(eq["total_reduce"]), _money(eq["total_closing"])])
    styles = {len(data) - 1: [("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), ACCENT_SOFT),
                              ("FONTNAME", (0, len(data) - 1), (-1, len(data) - 1), FONT_B)]}
    story.append(build_table(data, [60, 26, 26, 26, 26], row_styles=styles, font_size=7.8,
                             align={1: RIGHT, 2: RIGHT, 3: RIGHT, 4: RIGHT}))
    story += [Spacer(1, 8 * mm), signature_block(settings, date_to)]
    return _build(doc, story, settings, title)


# --------------------------------------------------------------------------
# Arus Kas
# --------------------------------------------------------------------------
def pdf_arus_kas(db, settings, path, date_from, date_to):
    cf = ledger.cash_flow(db, date_from, date_to)
    title = "LAPORAN ARUS KAS"
    doc = make_doc(path, settings, title)
    story = [Spacer(1, 2), P(title, "title"), P(_period_line(date_from, date_to), "subtitle")]
    labels = {"operasi": "Aktivitas Operasi", "investasi": "Aktivitas Investasi",
              "pendanaan": "Aktivitas Pendanaan"}
    data = [["URAIAN", "JUMLAH (Rp)"]]
    rows_track = []

    def add(label, value, bold=False, indent=0, bg=None):
        text = ("&nbsp;" * indent * 3) + esc(label)
        data.append([Paragraph(f"<b>{text}</b>" if bold else text, STY["small"]),
                     Paragraph(f"<b>{_money(value)}</b>" if bold else _money(value), STY["right"])])
        rows_track.append((len(data) - 1, bg))

    add("Saldo Kas Awal Periode", cf["saldo_awal"], bold=True)
    for key in ("operasi", "investasi", "pendanaan"):
        add(labels[key], "", bold=True)
        sec = cf[key]
        add("Penerimaan", sec["masuk"], indent=1)
        add("Pengeluaran", -sec["keluar"], indent=1)
        add(f"Arus Kas Neto {labels[key]}", sec["neto"], bold=True)
    add("Kenaikan (Penurunan) Kas", cf["kenaikan"], bold=True)
    add("Saldo Kas Akhir Periode", cf["saldo_akhir"], bold=True)
    rows_track.append((-1, ACCENT_SOFT))
    data.append([Paragraph("<b>SALDO AKHIR (TERVERIFIKASI)</b>", STY["small"]),
                 Paragraph(f"<b>{_money(cf['saldo_akhir'])}</b>", STY["right"])])
    styles = {len(data) - 1: [("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), ACCENT_SOFT)],
              len(data) - 2: [("BACKGROUND", (0, len(data) - 2), (-1, len(data) - 2), ACCENT_SOFT)]}
    story.append(build_table(data, [110, 60], row_styles=styles, font_size=8, align={1: RIGHT}))
    story.append(Spacer(1, 4 * mm))
    # rincian
    story.append(P("<b>RINCIAN MUTASI KAS & BANK</b>", "section"))
    story.append(Spacer(1, 2 * mm))
    detail = [["TANGGAL", "URAIAN", "MASUK", "KELUAR"]]
    _seen = set()
    for cat in ("operasi", "investasi", "pendanaan"):
        for side, key in (("masuk", "masuk"), ("keluar", "keluar")):
            for item in cf["details"][cat][side]:
                if item["amount"] <= 0:
                    continue
                detail.append([tanggal_short(item["date"]), item["desc"][:58],
                               _money(item["amount"]) if side == "masuk" else "",
                               _money(item["amount"]) if side == "keluar" else ""])
    total_in = sum(d["masuk"] for d in (cf["operasi"], cf["investasi"], cf["pendanaan"]))
    total_out = sum(d["keluar"] for d in (cf["operasi"], cf["investasi"], cf["pendanaan"]))
    detail.append(["", "JUMLAH", _money(total_in), _money(total_out)])
    styles = {len(detail) - 1: [("BACKGROUND", (0, len(detail) - 1), (-1, len(detail) - 1), ACCENT_SOFT),
                                ("FONTNAME", (0, len(detail) - 1), (-1, len(detail) - 1), FONT_B)]}
    story.append(build_table(detail, [18, 116, 18, 18], row_styles=styles, font_size=7.2,
                             align={0: CENTER, 2: RIGHT, 3: RIGHT}, cell_padding=2))
    story += [Spacer(1, 8 * mm), signature_block(settings, date_to)]
    return _build(doc, story, settings, title)


# --------------------------------------------------------------------------
# Pajak & Bagi Hasil
# --------------------------------------------------------------------------
def pdf_pajak(db, settings, path, year):
    from .closing import tax_outstanding
    tax = db.one("SELECT * FROM taxes WHERE year=?", (year,))
    title = "LAPORAN PAJAK & BAGI HASIL DESA"
    doc = make_doc(path, settings, title)
    story = [Spacer(1, 2), P(title, "title"), P(f"Tahun Buku {year}", "subtitle")]
    if not tax:
        story.append(P(f"Tutup buku tahun {year} belum dilakukan. Data pajak & bagi hasil belum tersedia.",
                       "muted"))
        return _build(doc, story, settings, title)
    out = tax_outstanding(db, year)
    from .money import fmt_rp, terbilang
    data = [["URAIAN", "NILAI"]]
    rows = [
        ("Omzet Tahunan (seluruh penjualan, termasuk BON)", rp(tax["omzet"])),
        ("Omzet Kas Terealisasi (tunai + QRIS + pelunasan)", rp(tax.get("cash_realized", 0))),
        ("Laba Bersih Sebelum Pajak & Bagi Hasil", rp(tax["net_before_tax"])),
        (f"PPh Final UMKM {tax['pph_rate']:g}% × Omzet", rp(tax["pph_amount"])),
        (f"Bagi Hasil Desa (PADes) — mode {tax['pades_mode']}", rp(tax["pades_amount"])),
        (f"Cadangan Kas BUMDes {tax['kas_bumdes_rate']:g}%", rp(tax["kas_bumdes_amount"])),
        ("Laba Bersih Setelah Pajak & Bagi Hasil", rp(tax["net_profit"])),
        ("PPh Final sudah disetor", rp(out["pph_paid"])),
        ("PPh Final belum disetor", rp(out["pph_outstanding"])),
        ("PADes sudah disetor", rp(out["pades_paid"])),
        ("PADes belum disetor", rp(out["pades_outstanding"])),
        ("Status", tax["status"]),
    ]
    for label, val in rows:
        data.append([label, val])
    styles = {len(data) - 7: [("BACKGROUND", (0, len(data) - 7), (-1, len(data) - 7), ACCENT_SOFT)],
              len(data) - 4: [("BACKGROUND", (0, len(data) - 4), (-1, len(data) - 4), ACCENT_SOFT)]}
    story.append(build_table(data, [110, 60], row_styles=styles, font_size=8.4,
                             align={1: RIGHT}, cell_padding=4.5, zebra=False))
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph(f"Bagi hasil Desa: <i>{esc(terbilang(tax['pades_amount']))}</i>", STY["small"]))
    story.append(Paragraph(f"PPh Final: <i>{esc(terbilang(tax['pph_amount']))}</i>", STY["small"]))
    story.append(Spacer(1, 4 * mm))
    story.append(P("Catatan: PPh Final UMKM dihitung 0,5% dari omzet sesuai PP 55/2022 (bukan PPN). "
                   "Bagi hasil Desa dapat menggunakan mode Persentase omzet, Nominal tetap, atau "
                   "Kas terealisasi — dapat diubah pada menu Pengaturan.", "muted"))
    story += [Spacer(1, 8 * mm), signature_block(settings, f"{year}-12-31")]
    return _build(doc, story, settings, title)


# --------------------------------------------------------------------------
# Rekap penjualan / omzet
# --------------------------------------------------------------------------
def pdf_rekap_penjualan(db, settings, path, date_from, date_to):
    title = "REKAPITULASI PENJUALAN"
    rows = db.query(
        "SELECT u.name AS unit_name, COUNT(si.id) AS n, COALESCE(SUM(si.qty),0) AS qty, "
        "COALESCE(SUM(si.subtotal),0) AS omzet, COALESCE(SUM(si.hpp*si.qty),0) AS hpp "
        "FROM sale_items si JOIN sales s ON s.id=si.sale_id LEFT JOIN units u ON u.id=si.unit_id "
        "WHERE s.biz_date BETWEEN ? AND ? AND s.voided=0 GROUP BY si.unit_id ORDER BY omzet DESC",
        (date_from, date_to))
    doc = make_doc(path, settings, title)
    story = [Spacer(1, 2), P(title, "title"), P(_period_line(date_from, date_to), "subtitle")]
    data = [["UNIT USAHA", "JML TRX", "QTY", "OMZET", "HPP", "MARGIN"]]
    total_o = total_h = 0
    for r in rows:
        omzet = int(r["omzet"] or 0)
        hpp = int(r["hpp"] or 0)
        total_o += omzet
        total_h += hpp
        data.append([r["unit_name"] or "-", n(r["n"]), f"{float(r['qty'] or 0):g}",
                     _money(omzet), _money(hpp), _money(omzet - hpp)])
    data.append(["TOTAL", "", "", _money(total_o), _money(total_h), _money(total_o - total_h)])
    styles = {len(data) - 1: [("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), ACCENT_SOFT),
                              ("FONTNAME", (0, len(data) - 1), (-1, len(data) - 1), FONT_B)]}
    story.append(build_table(data, [52, 18, 18, 30, 26, 26], row_styles=styles, font_size=8,
                             align={1: CENTER, 2: RIGHT, 3: RIGHT, 4: RIGHT, 5: RIGHT}))
    story += [Spacer(1, 8 * mm), signature_block(settings, date_to)]
    return _build(doc, story, settings, title)


# --------------------------------------------------------------------------
# Slip Gaji PDF (F4)
# --------------------------------------------------------------------------
def pdf_slip_gaji(db, settings, path, payroll):
    from .money import fmt_rp, terbilang
    from .payroll import get_payroll
    payroll = payroll or get_payroll(db, payroll["id"])
    title = "SLIP GAJI PENGURUS / ADMIN"
    doc = make_doc(path, settings, title)
    story = [Spacer(1, 2), P(title, "title"),
             P(f"No. {payroll['number']} — Periode {period_label(payroll['period'])}", "subtitle")]
    info = [
        ["Nama Penerima", ":", payroll["employee_name"]],
        ["Jabatan", ":", payroll["position"] or "-"],
        ["Periode Gaji", ":", period_label(payroll["period"])],
        ["Tanggal Slip", ":", tanggal_id(payroll["date"])],
        ["Status", ":", payroll["status"]],
    ]
    tinfo = Table([[Paragraph(f"<b>{esc(a)}</b>", STY["small"]), Paragraph(esc(b), STY["small"]),
                    Paragraph(esc(c), STY["small"])] for a, b, c in info],
                  colWidths=[38 * mm, 5 * mm, CONTENT_W - 43 * mm])
    tinfo.setStyle(TableStyle([("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                               ("BOTTOMPADDING", (0, -1), (-1, -1), 8), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(tinfo)
    data = [["NO", "KOMPONEN GAJI", "JUMLAH (Rp)"]]
    rows = [
        ("1", "Gaji Pokok", payroll["base_salary"]),
        ("2", "Tunjangan", payroll["tunjangan"]),
        ("3", "Potongan", -payroll["potongan"]),
    ]
    for no, label, amount in rows:
        data.append([no, label, _money(amount)])
    data.append(["", "TOTAL DITERIMA", _money(payroll["total"])])
    styles = {len(data) - 1: [("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), ACCENT_SOFT),
                              ("FONTNAME", (0, len(data) - 1), (-1, len(data) - 1), FONT_B),
                              ("FONTSIZE", (0, len(data) - 1), (-1, len(data) - 1), 9)]}
    story.append(build_table(data, [14, 110, 50], row_styles=styles, font_size=8.6,
                             align={0: CENTER, 2: RIGHT}, cell_padding=5.5))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(f"Terbilang: <i>{esc(terbilang(payroll['total']))}</i>", STY["small"]))
    if payroll.get("note"):
        story.append(P(f"Catatan: {esc(payroll['note'])}", "muted"))
    story.append(Spacer(1, 16 * mm))
    from reportlab.platypus import Table as T
    sign = T([[
        [Paragraph(esc(f"{settings.get('desa','Plipir')}, {tanggal_id(payroll['date'])}"), STY["body"]),
         Spacer(1, 16 * mm),
         Paragraph("<b><u>Penerima</u></b>", STY["body"]),
         Paragraph(esc(payroll["employee_name"]), STY["muted"])],
        [Paragraph("Bendahara,", STY["body"]), Spacer(1, 16 * mm),
         Paragraph(f"<b><u>{esc(settings.get('nama_bendahara',''))}</u></b>", STY["body"]),
         Paragraph(esc(settings.get("jabatan_bendahara", "Bendahara")), STY["muted"])],
        [Paragraph("Ketua BUMDes,", STY["body"]), Spacer(1, 16 * mm),
         Paragraph(f"<b><u>{esc(settings.get('nama_ketua',''))}</u></b>", STY["body"]),
         Paragraph(esc(settings.get("jabatan_ketua", "Ketua BUMDes")), STY["muted"])],
    ]], colWidths=[CONTENT_W / 3] * 3)
    sign.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(sign)
    return _build(doc, story, settings, title)
