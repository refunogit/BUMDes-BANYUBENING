"""Ekspor Excel (.xlsx) dengan rumus dinamis aktif (SUM, pengurangan, persentase)."""
from __future__ import annotations

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from . import ledger

BRAND = "0F766E"
BRAND_LIGHT = "CCFBF1"
GREY = "F3F4F6"
THIN = Side(style="thin", color="D1D5DB")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
MONEY_FMT = '#,##0;[Red]-#,##0'


def _header(ws, title: str, subtitle: str, settings: dict, ncols: int):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    c = ws.cell(row=1, column=1, value=settings.get("nama_bumdes", "BUMDes Banyu Bening").upper())
    c.font = Font(bold=True, size=14, color=BRAND)
    c.alignment = Alignment(horizontal="center")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    c = ws.cell(row=2, column=1, value=settings.get("alamat_bumdes", ""))
    c.font = Font(size=8, color="6B7280")
    c.alignment = Alignment(horizontal="center")
    ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=ncols)
    c = ws.cell(row=3, column=1, value=title)
    c.font = Font(bold=True, size=12)
    c.alignment = Alignment(horizontal="center")
    ws.merge_cells(start_row=4, start_column=1, end_row=4, end_column=ncols)
    c = ws.cell(row=4, column=1, value=subtitle)
    c.font = Font(size=9, color="6B7280")
    c.alignment = Alignment(horizontal="center")
    return 6


def _table_header(ws, row: int, headers: list[str], widths: list[int] | None = None):
    for i, h in enumerate(headers, start=1):
        c = ws.cell(row=row, column=i, value=h)
        c.font = Font(bold=True, color="FFFFFF", size=9)
        c.fill = PatternFill("solid", fgColor=BRAND)
        c.border = BORDER
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = ws.cell(row=row + 1, column=1)


def _style_row(ws, row: int, ncols: int, bold=False, money_cols=(), center_cols=(), fill=None):
    for col in range(1, ncols + 1):
        c = ws.cell(row=row, column=col)
        c.border = BORDER
        c.font = Font(bold=bold, size=9)
        if col in money_cols:
            c.number_format = MONEY_FMT
        if col in center_cols:
            c.alignment = Alignment(horizontal="center")
        if fill:
            c.fill = PatternFill("solid", fgColor=fill)


def _footer_sign(ws, row: int, settings: dict, date_str: str):
    from .pdf_base import tanggal_id
    row += 1
    ws.cell(row=row, column=1, value=f"{settings.get('desa','Plipir')}, {tanggal_id(date_str)}")
    row += 3
    ws.cell(row=row, column=1, value="Mengetahui,")
    last_col = max(3, ws.max_column - 2)
    ws.cell(row=row, column=last_col, value="Bendahara,")
    row += 3
    ws.cell(row=row, column=1, value=settings.get("nama_ketua", "")).font = Font(bold=True, underline="single")
    ws.cell(row=row, column=last_col, value=settings.get("nama_bendahara", "")).font = Font(
        bold=True, underline="single")


# --------------------------------------------------------------------------
# Jurnal Umum
# --------------------------------------------------------------------------
def xlsx_jurnal(db, settings, path, date_from, date_to):
    rows = db.query(
        "SELECT j.*, jl.account_code, jl.debit, jl.credit, a.name AS account_name "
        "FROM journals j JOIN journal_lines jl ON jl.journal_id=j.id "
        "LEFT JOIN accounts a ON a.code=jl.account_code WHERE j.biz_date BETWEEN ? AND ? "
        "ORDER BY j.biz_date, j.id, jl.id", (date_from, date_to))
    wb = Workbook()
    ws = wb.active
    ws.title = "Jurnal Umum"
    r = _header(ws, "JURNAL UMUM", f"Periode {date_from} s/d {date_to}", settings, 7)
    _table_header(ws, r, ["Tanggal", "No. Bukti", "Kode", "Nama Akun", "Keterangan", "Debit", "Kredit"],
                  [12, 16, 10, 32, 34, 14, 14])
    start = r + 1
    r = start
    for row in rows:
        ws.cell(row=r, column=1, value=row["biz_date"])
        ws.cell(row=r, column=2, value=row["number"])
        ws.cell(row=r, column=3, value=row["account_code"])
        ws.cell(row=r, column=4, value=row["account_name"])
        ws.cell(row=r, column=5, value=row["description"])
        ws.cell(row=r, column=6, value=int(row["debit"] or 0))
        ws.cell(row=r, column=7, value=int(row["credit"] or 0))
        _style_row(ws, r, 7, money_cols=(6, 7))

        r += 1
    ws.cell(row=r, column=4, value="JUMLAH").font = Font(bold=True)
    ws.cell(row=r, column=6, value=f"=SUM(F{start}:F{r-1})")
    ws.cell(row=r, column=7, value=f"=SUM(G{start}:G{r-1})")
    _style_row(ws, r, 7, bold=True, money_cols=(6, 7), fill=BRAND_LIGHT)
    r += 1
    ws.cell(row=r, column=4, value="SELISIH (harus 0)").font = Font(bold=True)
    ws.cell(row=r, column=6, value=f"=F{r-1}-G{r-1}")
    _style_row(ws, r, 7, bold=True, money_cols=(6,))
    _footer_sign(ws, r + 2, settings, date_to)
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# Neraca Saldo
# --------------------------------------------------------------------------
def xlsx_neraca_saldo(db, settings, path, date_from, date_to):
    tb = ledger.trial_balance(db, date_from, date_to)
    wb = Workbook()
    ws = wb.active
    ws.title = "Neraca Saldo"
    r = _header(ws, "NERACA SALDO", f"Periode {date_from} s/d {date_to}", settings, 5)
    _table_header(ws, r, ["Kode Akun", "Nama Akun", "Tipe", "Debit", "Kredit"], [12, 40, 16, 16, 16])
    start = r + 1
    r = start
    for row in tb["rows"]:
        if not row["debit"] and not row["credit"]:
            continue
        ws.cell(row=r, column=1, value=row["code"])
        ws.cell(row=r, column=2, value=row["name"])
        ws.cell(row=r, column=3, value=row["type"])
        ws.cell(row=r, column=4, value=row["debit"] or None)
        ws.cell(row=r, column=5, value=row["credit"] or None)
        _style_row(ws, r, 5, money_cols=(4, 5))
        r += 1
    ws.cell(row=r, column=2, value="JUMLAH").font = Font(bold=True)
    ws.cell(row=r, column=4, value=f"=SUM(D{start}:D{r-1})")
    ws.cell(row=r, column=5, value=f"=SUM(E{start}:E{r-1})")
    _style_row(ws, r, 5, bold=True, money_cols=(4, 5), fill=BRAND_LIGHT)
    r += 1
    ws.cell(row=r, column=2, value="SELISIH (harus 0)").font = Font(bold=True)
    ws.cell(row=r, column=4, value=f"=D{r-1}-E{r-1}")
    _style_row(ws, r, 5, bold=True, money_cols=(4,))
    _footer_sign(ws, r + 2, settings, date_to)
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# Laba Rugi
# --------------------------------------------------------------------------
def xlsx_laba_rugi(db, settings, path, date_from, date_to):
    inc = ledger.income_statement(db, date_from, date_to)
    wb = Workbook()
    ws = wb.active
    ws.title = "Laba Rugi"
    r = _header(ws, "LAPORAN LABA RUGI", f"Periode {date_from} s/d {date_to}", settings, 3)
    _table_header(ws, r, ["Kode", "Uraian", "Jumlah"], [12, 48, 18])
    ws.column_dimensions["C"].width = 18
    r += 1

    def put(label, amount, bold=False, fill=None, formula=None):
        nonlocal r
        ws.cell(row=r, column=2, value=label).font = Font(bold=bold, size=9)
        if formula:
            ws.cell(row=r, column=3, value=formula)
        elif amount is not None:
            ws.cell(row=r, column=3, value=int(amount))
        _style_row(ws, r, 3, bold=bold, money_cols=(3,), fill=fill)
        r += 1
        return r - 1

    put("PENDAPATAN", None, bold=True, fill=GREY)
    pend_start = r
    for p in inc["pendapatan"]:
        if p["contra"]:
            continue
        ws.cell(row=r, column=1, value=p["code"])
        put(p["name"], p["amount"])
    _pend_end = r - 1
    if inc["total_kontra"]:
        put("Diskon & Retur Penjualan", inc["total_kontra"])
    total_pend = put("TOTAL PENDAPATAN (NETO)", None, bold=True, fill=BRAND_LIGHT,
                     formula=f"=SUM(C{pend_start}:C{r-1})")
    put("HARGA POKOK PENJUALAN (HPP)", None, bold=True, fill=GREY)
    hpp_start = r
    for p in inc["hpp"]:
        ws.cell(row=r, column=1, value=p["code"])
        put(p["name"], p["amount"])
    total_hpp = put("TOTAL HPP", None, bold=True, fill=BRAND_LIGHT,
                    formula=f"=SUM(C{hpp_start}:C{r-1})")
    laba_kotor = put("LABA KOTOR", None, bold=True, fill=BRAND_LIGHT,
                     formula=f"=C{total_pend}-C{total_hpp}")
    put("BEBAN OPERASIONAL", None, bold=True, fill=GREY)
    op_start = r
    for p in inc["beban"]:
        if p["category"] != "operasional":
            continue
        ws.cell(row=r, column=1, value=p["code"])
        put(p["name"], p["amount"])
    total_op = put("TOTAL BEBAN OPERASIONAL", None, bold=True, fill=BRAND_LIGHT,
                   formula=f"=SUM(C{op_start}:C{r-1})")
    laba_op = put("LABA OPERASIONAL", None, bold=True, fill=BRAND_LIGHT,
                  formula=f"=C{laba_kotor}-C{total_op}")
    put("BEBAN NON-OPERASIONAL", None, bold=True, fill=GREY)
    nonop_start = r
    for p in inc["beban_non_operasional"]:
        ws.cell(row=r, column=1, value=p["code"])
        put(p["name"], p["amount"])
    total_nonop = put("TOTAL BEBAN NON-OPERASIONAL", None, bold=True, fill=BRAND_LIGHT,
                      formula=f"=SUM(C{nonop_start}:C{r-1})")
    laba = put("LABA / RUGI BERSIH", None, bold=True, fill=BRAND_LIGHT,
               formula=f"=C{laba_op}-C{total_nonop}")
    put("Margin Laba Bersih (%) terhadap Pendapatan", None,
        formula=f"=IF(C{total_pend}=0,0,C{laba}/C{total_pend})")
    ws.cell(row=r - 1, column=3).number_format = "0.00%"
    _footer_sign(ws, r + 2, settings, date_to)
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# Neraca
# --------------------------------------------------------------------------
def xlsx_neraca(db, settings, path, date_to):
    bs = ledger.balance_sheet(db, date_to)
    wb = Workbook()
    ws = wb.active
    ws.title = "Neraca"
    r = _header(ws, "NERACA", f"Per {date_to}", settings, 5)
    _table_header(ws, r, ["Kode", "Uraian", "Jumlah", "", ""], [12, 40, 18, 12, 18])
    r += 1

    def section(label):
        nonlocal r
        ws.cell(row=r, column=2, value=label).font = Font(bold=True, size=9)
        ws.cell(row=r, column=2).fill = PatternFill("solid", fgColor=GREY)
        r += 1

    def item(code, name, amount):
        nonlocal r
        ws.cell(row=r, column=1, value=code)
        ws.cell(row=r, column=2, value=name)
        ws.cell(row=r, column=3, value=int(amount))
        _style_row(ws, r, 3, money_cols=(3,))
        r += 1
        return r - 1

    section("ASET")
    a_start = r
    for a in bs["aset"]:
        item(a["code"], a["name"], a["amount"])
    total_aset = r
    ws.cell(row=r, column=2, value="TOTAL ASET").font = Font(bold=True)
    ws.cell(row=r, column=3, value=f"=SUM(C{a_start}:C{r-1})")
    _style_row(ws, r, 3, bold=True, money_cols=(3,), fill=BRAND_LIGHT)
    r += 2
    section("KEWAJIBAN")
    k_start = r
    for k in bs["kewajiban"]:
        item(k["code"], k["name"], k["amount"])
    ws.cell(row=r, column=2, value="TOTAL KEWAJIBAN").font = Font(bold=True)
    ws.cell(row=r, column=3, value=f"=SUM(C{k_start}:C{r-1})")
    _style_row(ws, r, 3, bold=True, money_cols=(3,), fill=BRAND_LIGHT)
    k_total = r
    r += 2
    section("EKUITAS")
    e_start = r
    for e in bs["ekuitas"]:
        item(e["code"], e["name"], e["amount"])
    e_total = r
    ws.cell(row=r, column=2, value="TOTAL EKUITAS").font = Font(bold=True)
    ws.cell(row=r, column=3, value=f"=SUM(C{e_start}:C{r-1})")
    _style_row(ws, r, 3, bold=True, money_cols=(3,), fill=BRAND_LIGHT)
    r += 1
    ws.cell(row=r, column=2, value="TOTAL KEWAJIBAN + EKUITAS").font = Font(bold=True)
    ws.cell(row=r, column=3, value=f"=C{k_total}+C{e_total}")
    _style_row(ws, r, 3, bold=True, money_cols=(3,), fill=BRAND_LIGHT)
    kp = r
    # kolom kanan: perbandingan
    ws.cell(row=total_aset, column=4, value="Selisih")
    ws.cell(row=total_aset, column=5, value=f"=C{total_aset}-C{kp}")
    ws.cell(row=total_aset, column=5).number_format = MONEY_FMT
    ws.cell(row=total_aset, column=4).font = Font(bold=True, size=9)
    _footer_sign(ws, r + 2, settings, date_to)
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# Buku Besar
# --------------------------------------------------------------------------
def xlsx_buku_besar(db, settings, path, account_code, date_from, date_to):
    info = ledger.ledger_entries(db, account_code, date_from, date_to)
    acc = info["account"] or {"code": account_code, "name": account_code}
    wb = Workbook()
    ws = wb.active
    ws.title = "Buku Besar"
    r = _header(ws, f"BUKU BESAR — {acc['code']} {acc['name']}",
                f"Periode {date_from} s/d {date_to}", settings, 6)
    _table_header(ws, r, ["Tanggal", "No. Bukti", "Keterangan", "Debit", "Kredit", "Saldo"],
                  [12, 16, 44, 16, 16, 18])
    r += 1
    ws.cell(row=r, column=3, value="Saldo Awal")
    ws.cell(row=r, column=6, value=info["opening"])
    _style_row(ws, r, 6, money_cols=(4, 5, 6), fill=GREY)
    start = r + 1
    r = start
    for row in info["rows"]:
        ws.cell(row=r, column=1, value=row["biz_date"])
        ws.cell(row=r, column=2, value=row["number"])
        ws.cell(row=r, column=3, value=row["description"])
        ws.cell(row=r, column=4, value=int(row["debit"] or 0))
        ws.cell(row=r, column=5, value=int(row["credit"] or 0))
        if r == start:
            ws.cell(row=r, column=6, value=f"=F{start-1}+D{r}-E{r}")
        else:
            ws.cell(row=r, column=6, value=f"=F{r-1}+D{r}-E{r}")
        _style_row(ws, r, 6, money_cols=(4, 5, 6))
        r += 1
    ws.cell(row=r, column=3, value="SALDO AKHIR").font = Font(bold=True)
    ws.cell(row=r, column=6, value=f"=F{r-1}" if r > start else f"=F{start-1}")
    _style_row(ws, r, 6, bold=True, money_cols=(4, 5, 6), fill=BRAND_LIGHT)
    _footer_sign(ws, r + 2, settings, date_to)
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# Arus Kas
# --------------------------------------------------------------------------
def xlsx_arus_kas(db, settings, path, date_from, date_to):
    cf = ledger.cash_flow(db, date_from, date_to)
    wb = Workbook()
    ws = wb.active
    ws.title = "Arus Kas"
    r = _header(ws, "LAPORAN ARUS KAS", f"Periode {date_from} s/d {date_to}", settings, 3)
    _table_header(ws, r, ["Kode", "Uraian", "Jumlah"], [10, 50, 18])
    r += 1
    first = r
    ws.cell(row=r, column=2, value="Saldo Kas Awal")
    ws.cell(row=r, column=3, value=cf["saldo_awal"])
    _style_row(ws, r, 3, bold=True, money_cols=(3,), fill=GREY)
    r += 1
    labels = {"operasi": "Aktivitas Operasi", "investasi": "Aktivitas Investasi",
              "pendanaan": "Aktivitas Pendanaan"}
    net_rows = []
    for key in ("operasi", "investasi", "pendanaan"):
        ws.cell(row=r, column=2, value=labels[key]).font = Font(bold=True, size=9)
        _style_row(ws, r, 3, bold=True, fill=GREY)
        r += 1
        ws.cell(row=r, column=2, value="  Penerimaan Kas")
        ws.cell(row=r, column=3, value=cf[key]["masuk"])
        _style_row(ws, r, 3, money_cols=(3,))
        r += 1
        ws.cell(row=r, column=2, value="  Pengeluaran Kas")
        ws.cell(row=r, column=3, value=-cf[key]["keluar"])
        _style_row(ws, r, 3, money_cols=(3,))
        r += 1
        ws.cell(row=r, column=2, value=f"  Arus Kas Neto {labels[key]}").font = Font(bold=True, size=9)
        ws.cell(row=r, column=3, value=f"=SUM(C{r-2}:C{r-1})")
        _style_row(ws, r, 3, bold=True, money_cols=(3,), fill=BRAND_LIGHT)
        net_rows.append(r)
        r += 1
    ws.cell(row=r, column=2, value="Kenaikan (Penurunan) Kas").font = Font(bold=True, size=9)
    ws.cell(row=r, column=3, value=f"=SUM({','.join(f'C{x}' for x in net_rows)})")
    _style_row(ws, r, 3, bold=True, money_cols=(3,), fill=BRAND_LIGHT)
    r += 1
    ws.cell(row=r, column=2, value="SALDO KAS AKHIR PERIODE").font = Font(bold=True, size=9)
    ws.cell(row=r, column=3, value=f"=C{first}+C{r-1}")
    _style_row(ws, r, 3, bold=True, money_cols=(3,), fill=BRAND_LIGHT)
    _footer_sign(ws, r + 2, settings, date_to)
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# Import / Export produk
# --------------------------------------------------------------------------
def xlsx_export_products(db, settings, path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Produk & Jasa"
    r = _header(ws, "MASTER PRODUK & JASA", "Format import/export — jangan ubah judul kolom", settings, 11)
    _table_header(ws, r, ["Kode", "Nama Produk", "Unit Usaha", "Kategori", "Tipe (barang/jasa)",
                          "HPP (Modal)", "Harga Jual", "Stok", "Min. Stok", "Satuan", "Aktif (1/0)"],
                  [12, 38, 16, 22, 16, 14, 14, 10, 10, 10, 10])
    r += 1
    for p in db.query(
            "SELECT p.*, u.name AS unit_name, u.code AS unit_code, c.name AS cat_name "
            "FROM products p LEFT JOIN units u ON u.id=p.unit_id "
            "LEFT JOIN categories c ON c.id=p.category_id ORDER BY u.sort, p.code"):
        vals = [p["code"] or "", p["name"], p["unit_code"], p["cat_name"] or "", p["type"],
                p["hpp"], p["price"], p["stock"], p["min_stock"], p["unit_label"] or "",
                p["active"]]
        for i, v in enumerate(vals, start=1):
            ws.cell(row=r, column=i, value=v)
        _style_row(ws, r, 11, money_cols=(6, 7), center_cols=(1, 8, 9, 11))
        r += 1
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# Perubahan Ekuitas
# --------------------------------------------------------------------------
def xlsx_ekuitas(db, settings, path, date_from, date_to):
    eq = ledger.equity_statement(db, date_from, date_to)
    wb = Workbook()
    ws = wb.active
    ws.title = "Perubahan Ekuitas"
    r = _header(ws, "LAPORAN PERUBAHAN EKUITAS", f"Periode {date_from} s/d {date_to}", settings, 5)
    _table_header(ws, r, ["Komponen Ekuitas", "Saldo Awal", "Penambahan", "Pengurangan", "Saldo Akhir"],
                  [36, 16, 16, 16, 16])
    start = r + 1
    r = start
    for row in eq["rows"]:
        ws.cell(row=r, column=1, value=row["name"])
        ws.cell(row=r, column=2, value=row["opening"])
        ws.cell(row=r, column=3, value=row["add"])
        ws.cell(row=r, column=4, value=row["reduce"])
        ws.cell(row=r, column=5, value=f"=B{r}+C{r}-D{r}")
        _style_row(ws, r, 5, money_cols=(2, 3, 4, 5))
        r += 1
    ws.cell(row=r, column=1, value="Laba / Rugi Periode Berjalan")
    ws.cell(row=r, column=3, value=eq["laba_berjalan"])
    ws.cell(row=r, column=5, value=eq["laba_berjalan"])
    _style_row(ws, r, 5, money_cols=(2, 3, 4, 5))
    laba_row = r
    r += 1
    ws.cell(row=r, column=1, value="TOTAL EKUITAS").font = Font(bold=True)
    ws.cell(row=r, column=2, value=f"=SUM(B{start}:B{r-2})")
    ws.cell(row=r, column=3, value=f"=SUM(C{start}:C{laba_row})")
    ws.cell(row=r, column=4, value=f"=SUM(D{start}:D{r-2})")
    ws.cell(row=r, column=5, value=f"=SUM(E{start}:E{laba_row})")
    _style_row(ws, r, 5, bold=True, money_cols=(2, 3, 4, 5), fill=BRAND_LIGHT)
    _footer_sign(ws, r + 2, settings, date_to)
    wb.save(path)
    return path


# --------------------------------------------------------------------------
# Pajak & Bagi Hasil
# --------------------------------------------------------------------------
def xlsx_pajak(db, settings, path, year):
    from .closing import tax_outstanding
    tax = db.one("SELECT * FROM taxes WHERE year=?", (year,))
    wb = Workbook()
    ws = wb.active
    ws.title = "Pajak & Bagi Hasil"
    r = _header(ws, "PAJAK & BAGI HASIL DESA", f"Tahun Buku {year}", settings, 3)
    _table_header(ws, r, ["Kode", "Uraian", "Nilai"], [10, 52, 20])
    r += 1
    first = r
    if not tax:
        ws.cell(row=r, column=2, value=f"Tutup buku tahun {year} belum dilakukan")
        wb.save(path)
        return path
    out = tax_outstanding(db, year)
    rows = [
        ("omzet", "Omzet Tahunan", tax["omzet"]),
        ("omzet_kas", "Omzet Kas Terealisasi", tax.get("cash_realized", 0)),
        ("laba", "Laba Bersih Sebelum Pajak", tax["net_before_tax"]),
        ("pph", f"PPh Final UMKM {tax['pph_rate']:g}% (omzet × %) ", tax["pph_amount"]),
        ("pades", "Bagi Hasil Desa (PADes)", tax["pades_amount"]),
        ("kas", "Cadangan Kas BUMDes", tax["kas_bumdes_amount"]),
        ("net", "Laba Bersih Setelah Pajak", tax["net_profit"]),
    ]
    for code, label, val in rows:
        ws.cell(row=r, column=1, value=code)
        ws.cell(row=r, column=2, value=label)
        ws.cell(row=r, column=3, value=int(val or 0))
        _style_row(ws, r, 3, money_cols=(3,))
        r += 1
    # rumus dinamis referensi omzet
    ws.cell(row=r, column=2, value="Verifikasi PPh (omzet × rate%)")
    ws.cell(row=r, column=3, value=f"=ROUND(C{first}*{float(tax['pph_rate'])/100},0)")
    _style_row(ws, r, 3, bold=True, money_cols=(3,), fill=BRAND_LIGHT)
    r += 1
    ws.cell(row=r, column=2, value="Selisih PPh")
    ws.cell(row=r, column=3, value=f"=C{r-1}-C{first+3}")
    _style_row(ws, r, 3, money_cols=(3,))
    r += 2
    ws.cell(row=r, column=2, value="Status setor PPh (belum)")
    ws.cell(row=r, column=3, value=out["pph_outstanding"])
    _style_row(ws, r, 3, money_cols=(3,))
    r += 1
    ws.cell(row=r, column=2, value="Status setor PADes (belum)")
    ws.cell(row=r, column=3, value=out["pades_outstanding"])
    _style_row(ws, r, 3, money_cols=(3,))
    _footer_sign(ws, r + 2, settings, f"{year}-12-31")
    wb.save(path)
    return path
