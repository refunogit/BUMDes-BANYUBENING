"""Mesin transaksi kasir: penjualan, pembayaran, piutang, invoice."""
from __future__ import annotations

import json

from . import ledger
from .catalog import calc_banner, calc_pln, get_unit, stock_move
from .money import as_dict, fmt_rp, to_float, to_int
from .timeutil import in_operational_hours, month_bounds, now_str

PAYMENT_LABEL = {"tunai": "TUNAI", "qris": "QRIS", "bon": "BON"}
PAYMENT_STATUS = {"tunai": "LUNAS - TUNAI", "qris": "LUNAS - QRIS", "bon": "BON / PIUTANG"}


class SaleError(ValueError):
    pass


def payment_account(payment: str) -> str:
    return {"tunai": ledger.KAS_TUNAI, "qris": ledger.KAS_QRIS, "bon": ledger.PIUTANG}.get(payment, ledger.KAS_TUNAI)


def _unit_revenue_account(db, unit_id) -> str:
    unit = db.one("SELECT revenue_code FROM units WHERE id=?", (to_int(unit_id),))
    return (unit or {}).get("revenue_code") or "4-160"


def _unit_cost_account(db, unit_id) -> str:
    unit = db.one("SELECT cogs_code FROM units WHERE id=?", (to_int(unit_id),))
    return (unit or {}).get("cogs_code") or "5-100"


def _cost_credit_account(db, unit_id) -> str:
    unit = db.one("SELECT code FROM units WHERE id=?", (to_int(unit_id),))
    if unit and unit["code"] in ("LISTRIK", "PULSA"):
        return ledger.DEPOSIT_PPOB
    return ledger.PERSEDIAAN


MAX_QTY = 1_000_000          # batas kewajaran kuantitas per baris
MAX_PRICE = 1_000_000_000    # batas kewajaran harga satuan (Rp 1 miliar)
MAX_FUTURE_DAYS = 0          # transaksi tidak boleh bertanggal masa depan
MIN_YEAR = 2020              # batas bawah tahun buku BUMDes
MAX_PAST_DAYS = 3660         # ~10 tahun ke belakang


def valid_date(raw: str | None, label: str = "Tanggal") -> str:
    """Validasi tanggal transaksi: format benar, bukan masa depan, tidak terlalu lampau.

    Tanggal salah ketik (mis. 2062 atau 2019) akan menggeser laporan periode,
    jadi harus ditolak di pintu masuk.
    """
    from datetime import date as _date, datetime as _dt

    if not raw:
        return ""

    txt = str(raw).strip()
    # terima "YYYY-MM-DD" maupun "YYYY-MM-DD HH:MM:SS"
    core = txt[:10]
    try:
        _dt.strptime(core, "%Y-%m-%d")
    except ValueError:
        raise SaleError(f"{label} tidak valid (format harus YYYY-MM-DD)")

    d = _date.fromisoformat(core)
    today = _date.today()
    if d.year < MIN_YEAR:
        raise SaleError(f"{label} terlalu lampau (sebelum tahun {MIN_YEAR})")
    if (today - d).days > MAX_PAST_DAYS:
        raise SaleError(f"{label} terlalu lampau (lebih dari 10 tahun)")
    if (d - today).days > MAX_FUTURE_DAYS:
        raise SaleError(
            f"{label} tidak boleh melebihi hari ini ({today.isoformat()})"
        )
    return txt


def build_item(db, settings: dict, raw: dict) -> dict:
    """Normalisasi satu item keranjang menjadi data sale_items siap simpan.

    Validasi di sini adalah garis pertahanan terakhir: keranjang dikirim dari
    browser, jadi kuantitas, harga, dan HPP tidak boleh dipercaya begitu saja.
    """
    kind = raw.get("kind") or "catalog"

    # --- kuantitas: wajib > 0 dan wajar -------------------------------------
    try:
        qty = float(raw.get("qty", 1))
    except (TypeError, ValueError):
        raise SaleError("Kuantitas tidak valid")
    if qty != qty or qty in (float("inf"), float("-inf")):
        raise SaleError("Kuantitas tidak valid")
    if qty <= 0:
        raise SaleError("Kuantitas harus lebih dari nol")
    if qty > MAX_QTY:
        raise SaleError(f"Kuantitas melebihi batas wajar ({MAX_QTY:g})")
    # bulatkan ke 3 desimal agar tidak ada sisa pecahan aneh
    qty = round(qty, 3)

    for fld, label in (("price", "Harga"), ("hpp", "HPP"), ("discount", "Diskon")):
        val = raw.get(fld)
        if val is None:
            continue
        try:
            fval = float(val)
        except (TypeError, ValueError):
            raise SaleError(f"{label} tidak valid")
        if fval < 0:
            raise SaleError(f"{label} tidak boleh negatif")
        if fld == "price" and fval > MAX_PRICE:
            raise SaleError("Harga melebihi batas wajar")

    unit_label = raw.get("unit_label") or "pcs"
    item = {
        "product_id": to_int(raw.get("product_id")) or None,
        "unit_id": to_int(raw.get("unit_id")),
        "code": raw.get("code") or None,
        "name": raw.get("name") or "Item",
        "type": raw.get("type") or "jasa",
        "qty": qty,
        "unit_label": unit_label,
        "price": to_int(raw.get("price")),
        "hpp": to_int(raw.get("hpp")),
        "discount": to_int(raw.get("discount")),
        "meta": raw.get("meta") or {},
        "kind": kind,
    }
    # ---- Banner (hitung ulang di server agar konsisten) ----
    if kind == "banner":
        meta = item["meta"] or {}
        calc = calc_banner(
            db, settings,
            meta.get("length", 100), meta.get("width", 100), meta.get("unit", "cm"),
            bool(meta.get("design")), meta.get("mata_ayam", 0),
            meta.get("rate_m2"), meta.get("rate_design"), meta.get("rate_mata_ayam"),
        )
        unit = get_unit(db, "BANNER")
        item["unit_id"] = unit["id"] if unit else item["unit_id"]
        item["code"] = None
        item["name"] = f"Banner {calc['spec']}"
        item["price"] = calc["total"]
        item["hpp"] = to_int(meta.get("hpp")) or 0
        item["qty"] = 1
        item["unit_label"] = "m²"
        item["meta"] = calc
        item["type"] = "jasa"
        item["subtotal"] = calc["total"]
        item["revenue"] = calc["total"]
    # ---- Listrik PLN ----
    elif kind == "pln":
        meta = item["meta"] or {}
        calc = calc_pln(db, settings, meta.get("tagihan", 0), meta.get("denda", 0),
                        meta.get("admin"), meta.get("layanan"))
        unit = get_unit(db, "LISTRIK")
        item["unit_id"] = unit["id"] if unit else item["unit_id"]
        item["name"] = f"Tagihan Listrik PLN — {meta.get('name') or ''} ({meta.get('idpel') or ''})".strip()
        item["code"] = meta.get("idpel")
        item["qty"] = 1
        item["unit_label"] = "tagihan"
        item["price"] = calc["total"]
        item["hpp"] = calc["tagihan"] + calc["denda"] + calc["admin"]
        item["subtotal"] = calc["total"]
        item["revenue"] = calc["revenue"]
        # pertahankan identitas pelanggan agar struk PLN lengkap
        merged = dict(meta)
        merged.update(calc)
        merged.setdefault("pemakaian", meta.get("pemakaian", ""))
        merged.setdefault("blth", meta.get("blth", ""))
        item["meta"] = merged
        item["type"] = "jasa"
        item["kind"] = "pln"
    # ---- Pulsa / paket data ----
    elif kind == "pulsa":
        meta = item["meta"] or {}
        margin = to_int(meta.get("margin"))
        price = to_int(meta.get("price")) or item["price"]
        hpp = to_int(meta.get("hpp"))
        if margin == 0 and price and hpp:
            margin = price - hpp
        if price == 0 and hpp:
            price = hpp + margin
        if hpp == 0 and price:
            hpp = price - margin
        unit = get_unit(db, "PULSA")
        item["unit_id"] = unit["id"] if unit else item["unit_id"]
        item["name"] = meta.get("name") or f"Pulsa {meta.get('nominal', '')}"
        item["code"] = None
        item["qty"] = 1
        item["price"] = price
        item["hpp"] = hpp
        item["subtotal"] = price
        item["revenue"] = margin if margin else price - hpp
        item["meta"] = meta
        item["type"] = "jasa"
        item["kind"] = "pulsa"
    else:
        # retail / katalog
        if item["product_id"]:
            product = db.one("SELECT * FROM products WHERE id=?", (item["product_id"],))
            if not product:
                raise SaleError(f"Produk id {item['product_id']} tidak ditemukan")
            item["unit_id"] = product["unit_id"]
            item["code"] = product["code"]
            item["name"] = raw.get("name") or product["name"]
            item["type"] = product["type"]
            # HPP SELALU dari katalog — nilai dari browser tidak dipakai, karena
            # HPP menentukan laba kotor dan laporan keuangan.
            item["hpp"] = to_int(product["hpp"])
            # Harga boleh turun (diskon negosiasi), tetapi TIDAK boleh naik di
            # atas harga katalog dan tidak boleh di bawah nol. Kenaikan harga
            # harus lewat master produk agar tercatat & konsisten.
            base_price = to_int(product["price"])
            asked = raw.get("price")
            if asked is None:
                item["price"] = base_price
            else:
                asked = to_int(asked)
                if asked > base_price:
                    raise SaleError(
                        f"Harga {product['name']} melebihi harga katalog "
                        f"({fmt_rp(asked)} > {fmt_rp(base_price)}). "
                        f"Ubah harga di master produk bila memang perlu naik."
                    )
                item["price"] = max(0, asked)
            item["unit_label"] = raw.get("unit_label") or product["unit_label"] or "pcs"
            if product["type"] == "barang" and qty > to_float(product["stock"]):
                raise SaleError(f"Stok {product['name']} tidak cukup (tersisa {product['stock']:g})")
        elif not item["unit_id"]:
            default_unit = db.one("SELECT id FROM units WHERE code='ATK'")
            item["unit_id"] = default_unit["id"] if default_unit else 1
        gross = item["price"] * qty
        item["discount"] = min(to_int(item["discount"]), int(gross))
        item["subtotal"] = int(round(gross - item["discount"]))
        item["revenue"] = item["subtotal"]
    item["discount"] = min(to_int(item["discount"]), to_int(item["subtotal"]))
    item["subtotal"] = to_int(item["subtotal"]) - item["discount"]
    return item


def create_sale(db, settings: dict, payload: dict, user: dict | None = None,
                idempotency_key: str = "") -> dict:
    """Buat transaksi penjualan lengkap + jurnal double-entry."""
    items_raw = payload.get("items") or []
    if not items_raw:
        raise SaleError("Keranjang kosong")
    payment = (payload.get("payment") or "tunai").lower()
    if payment not in ("tunai", "qris", "bon"):
        raise SaleError("Metode pembayaran tidak valid")
    customer_id = to_int(payload.get("customer_id")) or None
    customer = db.one("SELECT * FROM customers WHERE id=?", (customer_id,)) if customer_id else None
    if payment == "bon":
        if not customer:
            raise SaleError("Transaksi BON wajib memilih pelanggan terdaftar")
        if customer.get("type") == "umum":
            raise SaleError("Pelanggan umum tidak dapat bertransaksi BON. Daftarkan pelanggan terlebih dahulu.")

    # tanggal transaksi opsional; bila diisi wajib wajar
    biz_date = valid_date(payload.get("date") or payload.get("biz_date"), "Tanggal transaksi")

    items = [build_item(db, settings, raw) for raw in items_raw]
    subtotal = sum(i["subtotal"] for i in items)
    header_discount = min(to_int(payload.get("discount")), subtotal)
    sub_after = subtotal - header_discount
    rounding = to_int(payload.get("rounding"))
    total = sub_after + rounding
    if total < 0:
        raise SaleError("Total tidak valid")
    paid = to_int(payload.get("paid"))
    if payment == "tunai":
        if paid <= 0:
            paid = total
        if paid < total:
            raise SaleError("Uang tunai kurang dari total")
        change = paid - total
    else:
        paid = total
        change = 0

    date = (biz_date or now_str())[:19]
    off_hours = 0 if in_operational_hours(date, settings.get("jam_buka", "08:00"), settings.get("jam_tutup", "15:00")) else 1
    kind = "pln" if any(i["kind"] == "pln" for i in items) else ("pulsa" if any(i["kind"] == "pulsa" for i in items) else "retail")
    number = ledger.next_number(db, "TRX", date)
    shift = db.one("SELECT * FROM shifts WHERE status='OPEN' ORDER BY id DESC LIMIT 1")
    cogs_total = sum(i["hpp"] * i["qty"] if i["kind"] == "catalog" else i["hpp"] for i in items)
    omzet_total = sum(i["revenue"] for i in items) - header_discount

    with db.tx():
        # Kunci tulis database (BEGIN IMMEDIATE) sudah aktif di dalam db.tx().
        # Periksa ulang stok di sini: dua kasir yang menekan "Bayar" hampir
        # bersamaan tidak boleh membuat stok barang menjadi minus.
        for item in items:
            if item["product_id"] and item["type"] == "barang":
                fresh = db.one("SELECT stock, name FROM products WHERE id=?", (item["product_id"],))
                if not fresh:
                    raise SaleError("Produk tidak ditemukan saat menyimpan transaksi")
                if to_float(item["qty"]) > to_float(fresh["stock"]):
                    raise SaleError(
                        f"Stok {fresh['name']} tidak cukup (tersisa {fresh['stock']:g})"
                    )
        cur = db.execute(
            "INSERT INTO sales(number,date,biz_date,customer_id,customer_name,payment,subtotal,discount,"
            "rounding,total,paid,change,omzet,cogs,status,kind,meta,note,journal_id,off_hours,shift_id,"
            "cashier_id,cashier,created_at,idempotency_key) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (number, date, date[:10], customer_id, (customer or {}).get("name") or "Pelanggan Umum",
             payment, subtotal, header_discount, rounding, total, paid, change, omzet_total, cogs_total,
             "BON" if payment == "bon" else "LUNAS", kind, json.dumps(payload.get("meta") or {}),
             payload.get("note"), None, off_hours, shift["id"] if shift else None,
             (user or {}).get("id"), (user or {}).get("name") or "Kasir", now_str(),
             idempotency_key or None),
        )
        sale_id = cur.lastrowid
        for item in items:
            db.execute(
                "INSERT INTO sale_items(sale_id,product_id,unit_id,code,name,type,qty,unit_label,price,"
                "hpp,discount,subtotal,revenue,meta) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (sale_id, item["product_id"], item["unit_id"], item["code"], item["name"], item["type"],
                 item["qty"], item["unit_label"], item["price"], item["hpp"], item["discount"],
                 item["subtotal"], item["revenue"], json.dumps(item["meta"] or {})),
            )
            if item["kind"] == "catalog" and item["product_id"] and item["type"] == "barang":
                product = db.one("SELECT * FROM products WHERE id=?", (item["product_id"],))
                if product:
                    stock_move(db, product, "keluar", -item["qty"], item["hpp"], number,
                               "Penjualan kasir", (user or {}).get("id"))

        # ---- Jurnal ----
        lines: list[tuple[str, int, int]] = []
        lines.append((payment_account(payment), total, 0))
        if header_discount:
            lines.append(("4-170", header_discount, 0))
        rev_by_unit: dict[int, int] = {}
        cost_by_unit: dict[int, int] = {}
        for item in items:
            uid = to_int(item["unit_id"])
            rev_by_unit[uid] = rev_by_unit.get(uid, 0) + to_int(item["subtotal"])
            if item["hpp"]:
                cost = int(round(item["hpp"] * item["qty"])) if item["kind"] == "catalog" else item["hpp"]
                cost_by_unit[uid] = cost_by_unit.get(uid, 0) + cost
        for uid, amount in rev_by_unit.items():
            if amount:
                lines.append((_unit_revenue_account(db, uid), 0, amount))
        for uid, amount in cost_by_unit.items():
            if amount:
                lines.append((_unit_cost_account(db, uid), amount, 0))
                lines.append((_cost_credit_account(db, uid), 0, amount))
        desc = f"Penjualan {number}"
        if payment == "bon":
            desc += f" (BON — {customer['name']})"
        jid = ledger.post_journal(
            db, date, desc, lines, source="sale", ref=number,
            user_id=(user or {}).get("id"), locked=True,
        )
        db.execute("UPDATE sales SET journal_id=? WHERE id=?", (jid, sale_id))

        # ---- Piutang ----
        receivable_id = None
        if payment == "bon":
            due = payload.get("due_date") or _default_due_date(date)
            cur = db.execute(
                "INSERT INTO receivables(sale_id,customer_id,amount,paid_total,due_date,status,note,created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (sale_id, customer_id, total, 0, due, "BELUM_LUNAS", payload.get("note"), now_str()),
            )
            receivable_id = cur.lastrowid

    sale = db.one("SELECT * FROM sales WHERE id=?", (sale_id,))
    sale["items"] = get_sale_items(db, sale_id)
    sale["receivable_id"] = receivable_id
    sale["status_label"] = PAYMENT_STATUS.get(payment, sale["status"])
    return sale


def _default_due_date(date: str) -> str:
    y, m, d = in_days(date, 30)
    return y


def in_days(date: str, days: int) -> tuple[str, str, str]:
    from datetime import date as _date, timedelta
    dt = _date.fromisoformat(date[:10]) + timedelta(days=days)
    return dt.isoformat(), dt.strftime("%d/%m/%Y"), dt.strftime("%Y-%m-%d")


def get_sale_items(db, sale_id: int) -> list[dict]:
    rows = db.query("SELECT * FROM sale_items WHERE sale_id=? ORDER BY id", (sale_id,))
    for r in rows:
        r["meta"] = as_dict(r.get("meta"))
    return rows


def void_sale(db, sale_id: int, reason: str, user: dict | None = None) -> dict:
    sale = db.one("SELECT * FROM sales WHERE id=?", (sale_id,))
    if not sale:
        raise SaleError("Transaksi tidak ditemukan")
    if sale.get("voided"):
        raise SaleError("Transaksi sudah dibatalkan")
    if sale["payment"] == "bon":
        rec = db.one("SELECT * FROM receivables WHERE sale_id=?", (sale_id,))
        if rec and to_int(rec["paid_total"]) > 0:
            raise SaleError("Piutang sudah ada pembayaran, tidak dapat dibatalkan")
    items = get_sale_items(db, sale_id)
    with db.tx():
        lines = [(payment_account(sale["payment"]), 0, to_int(sale["total"]))]
        if to_int(sale["discount"]):
            lines.append(("4-170", 0, to_int(sale["discount"])))
        rev_by_unit: dict[int, int] = {}
        cost_by_unit: dict[int, int] = {}
        for item in items:
            uid = to_int(item["unit_id"])
            rev_by_unit[uid] = rev_by_unit.get(uid, 0) + to_int(item["subtotal"])
            item_cost = int(round(item["hpp"] * item["qty"])) if item["type"] == "barang" else to_int(item["hpp"])
            if item_cost:
                cost_by_unit[uid] = cost_by_unit.get(uid, 0) + item_cost
            if item["product_id"] and item["type"] == "barang":
                product = db.one("SELECT * FROM products WHERE id=?", (item["product_id"],))
                if product:
                    stock_move(db, product, "masuk", to_float(item["qty"]), item["hpp"],
                               sale["number"], "Pembatalan transaksi", (user or {}).get("id"))
        for uid, amount in rev_by_unit.items():
            lines.append((_unit_revenue_account(db, uid), amount, 0))
        for uid, amount in cost_by_unit.items():
            lines.append((_unit_cost_account(db, uid), 0, amount))
            lines.append((_cost_credit_account(db, uid), amount, 0))
        rev = ledger.post_journal(
            db, now_str(), f"PEMBATALAN {sale['number']}: {reason}", lines,
            source="void", ref=sale["number"], user_id=(user or {}).get("id"), locked=True,
        )
        db.execute(
            "UPDATE sales SET voided=1, void_reason=?, journal_id=? WHERE id=?",
            (reason, rev, sale_id),
        )
        db.execute("UPDATE receivables SET status='DIBATALKAN' WHERE sale_id=?", (sale_id,))
    return {"ok": True, "sale": db.one("SELECT * FROM sales WHERE id=?", (sale_id,))}


# --------------------------------------------------------------------------
# Piutang & pembayaran
# --------------------------------------------------------------------------
def pay_receivable(db, settings: dict, receivable_id: int, amount: int, method: str = "tunai",
                   date: str | None = None, note: str = "", user: dict | None = None,
                   invoice_id: int | None = None) -> dict:
    rec = db.one("SELECT * FROM receivables WHERE id=?", (receivable_id,))
    if not rec:
        raise SaleError("Piutang tidak ditemukan")
    amount = to_int(amount)
    remaining = to_int(rec["amount"]) - to_int(rec["paid_total"])
    if amount <= 0:
        raise SaleError("Nominal pembayaran tidak valid")
    if amount > remaining:
        raise SaleError(f"Nominal melebihi sisa piutang ({remaining})")
    date = (date or now_str())[:19]
    with db.tx():
        jid = ledger.post_journal(
            db, date, f"Pembayaran piutang #{rec['id']}", [
                (payment_account(method), amount, 0),
                (ledger.PIUTANG, 0, amount),
            ], source="receivable_payment", ref=str(rec["sale_id"] or rec["id"]),
            user_id=(user or {}).get("id"), locked=True,
        )
        db.execute(
            "INSERT INTO receivable_payments(receivable_id,invoice_id,date,biz_date,amount,method,note,journal_id,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (receivable_id, invoice_id, date, date[:10], amount, method, note, jid, now_str()),
        )
        paid = to_int(rec["paid_total"]) + amount
        status = "LUNAS" if paid >= to_int(rec["amount"]) else "SEBAGIAN"
        db.execute("UPDATE receivables SET paid_total=?, status=? WHERE id=?", (paid, status, receivable_id))
        if rec.get("sale_id"):
            db.execute("UPDATE sales SET status=? WHERE id=?",
                       ("LUNAS - BON" if status == "LUNAS" else "BON / PIUTANG", rec["sale_id"]))
        if invoice_id:
            invoice = db.one("SELECT * FROM invoices WHERE id=?", (invoice_id,))
            if invoice:
                paid_inv = to_int(invoice["paid_total"]) + amount
                balance = max(0, to_int(invoice["total"]) - paid_inv)
                inv_status = "paid" if balance == 0 else ("partial" if paid_inv else "unpaid")
                db.execute("UPDATE invoices SET paid_total=?, balance=?, status=?, updated_at=? WHERE id=?",
                           (paid_inv, balance, inv_status, now_str(), invoice_id))
    return {
        "ok": True, "paid_total": paid, "status": status,
        "receivable": db.one("SELECT * FROM receivables WHERE id=?", (receivable_id,)),
    }


def unbilled_receivables(db, customer_id: int) -> list[dict]:
    """Piutang pelanggan yang belum dimasukkan ke invoice."""
    rows = db.query(
        "SELECT r.*, s.number AS sale_number, s.date AS sale_date, s.payment, "
        "(r.amount - r.paid_total) AS remaining "
        "FROM receivables r LEFT JOIN sales s ON s.id=r.sale_id "
        "WHERE r.customer_id=? AND r.status IN ('BELUM_LUNAS','SEBAGIAN') "
        "AND s.voided=0 AND s.id NOT IN "
        "(SELECT DISTINCT s2.id FROM invoice_items ii JOIN sales s2 ON s2.number=ii.code) "
        "ORDER BY r.id",
        (customer_id,),
    )
    return [r for r in rows if to_int(r["remaining"]) > 0]


# --------------------------------------------------------------------------
# Invoice
# --------------------------------------------------------------------------
def create_invoice(db, payload: dict, user: dict | None = None) -> dict:
    from .invoice import save_invoice
    return save_invoice(db, payload, user)


def due_default(date: str, days: int = 30) -> str:
    return in_days(date, days)[0]


def month_omzet(db, year: int, month: int) -> int:
    start, end = month_bounds(year, month)
    return to_int(db.scalar(
        "SELECT SUM(omzet) FROM sales WHERE biz_date BETWEEN ? AND ? AND voided=0", (start, end), 0))
