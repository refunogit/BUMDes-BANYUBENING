"""Kas keluar / operasional, restok, dan setoran deposit PPOB."""
from __future__ import annotations

import json

from . import ledger
from .catalog import stock_move
from .money import fmt_rp, to_float, to_int
from .sales import valid_date
from .timeutil import now_str

METHOD_ACCOUNT = {"tunai": ledger.KAS_TUNAI, "qris": ledger.KAS_QRIS, "bank": ledger.KAS_QRIS, "kredit": ledger.UTANG_USAHA}


# --------------------------------------------------------------------------
# Pengeluaran / operasional
# --------------------------------------------------------------------------
def create_expense(db, payload: dict, user: dict | None = None) -> dict:
    amount = to_int(payload.get("amount"))
    if amount <= 0:
        raise ValueError("Nominal pengeluaran tidak valid")
    account_code = payload.get("account_code") or "6-160"
    acc = db.one("SELECT * FROM accounts WHERE code=? AND type='beban'", (account_code,))
    if not acc:
        raise ValueError("Akun beban tidak ditemukan")
    method = payload.get("method") or "tunai"
    pay_acc = payload.get("payment_account") or METHOD_ACCOUNT.get(method, ledger.KAS_TUNAI)
    if method == "kredit":
        pay_acc = ledger.UTANG_USAHA
    date = (valid_date(payload.get("date"), "Tanggal pengeluaran") or now_str())[:19]
    # Kas fisik tidak boleh minus: uang di laci / saldo QRIS harus menutup
    # pengeluaran. Pengeluaran kredit (utang usaha) dikecualikan karena tidak
    # menarik kas.
    if method != "kredit":
        saldo = ledger.cash_balance(db, pay_acc)
        if amount > saldo:
            nama = {"1-100": "kas tunai", "1-101": "saldo QRIS"}.get(pay_acc, "saldo kas")
            raise ValueError(
                f"Saldo {nama} tidak cukup: tersedia {fmt_rp(saldo)}, "
                f"diminta {fmt_rp(amount)}"
            )
    number = ledger.next_number(db, "KAS", date)
    desc = payload.get("description") or acc["name"]
    with db.tx():
        jid = ledger.post_journal(
            db, date, f"Pengeluaran {number}: {desc}", [
                (account_code, amount, 0),
                (pay_acc, 0, amount),
            ], source="expense", ref=number, user_id=(user or {}).get("id"), locked=True,
        )
        cur = db.execute(
            "INSERT INTO expenses(number,date,biz_date,account_code,description,amount,method,"
            "payment_account,note,journal_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (number, date, date[:10], account_code, desc, amount, method, pay_acc,
             payload.get("note"), jid, now_str()),
        )
    return db.one("SELECT * FROM expenses WHERE id=?", (cur.lastrowid,))


def delete_expense(db, expense_id: int):
    exp = db.one("SELECT * FROM expenses WHERE id=?", (expense_id,))
    if not exp:
        raise ValueError("Pengeluaran tidak ditemukan")
    with db.tx():
        jid = to_int(exp["journal_id"]) or None
        db.execute("DELETE FROM expenses WHERE id=?", (expense_id,))
        ledger.delete_journal(db, jid)
    return {"ok": True}


def expense_rows(db, date_from: str | None = None, date_to: str | None = None) -> list[dict]:
    sql = ("SELECT e.*, a.name AS account_name FROM expenses e LEFT JOIN accounts a ON a.code=e.account_code "
           "WHERE 1=1")
    params = []
    if date_from:
        sql += " AND e.biz_date >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND e.biz_date <= ?"
        params.append(date_to)
    sql += " ORDER BY e.date DESC, e.id DESC"
    return db.query(sql, params)


# --------------------------------------------------------------------------
# Restok barang
# --------------------------------------------------------------------------
def create_restock(db, payload: dict, user: dict | None = None) -> dict:
    items = payload.get("items") or []
    if not items:
        raise ValueError("Item restok kosong")
    date = (payload.get("date") or now_str())[:19]
    method = payload.get("method") or "tunai"
    total = 0
    clean = []
    for it in items:
        product = db.one("SELECT * FROM products WHERE id=?", (to_int(it.get("product_id")),))
        if not product:
            raise ValueError("Produk tidak ditemukan")
        qty = to_float(it.get("qty"))
        if qty <= 0:
            raise ValueError("Qty restok harus > 0")
        cost = to_int(it.get("cost")) or to_int(product["hpp"])
        subtotal = int(round(qty * cost))
        clean.append({"product": product, "qty": qty, "cost": cost, "subtotal": subtotal})
        total += subtotal
    pay_acc = METHOD_ACCOUNT.get(method, ledger.KAS_TUNAI)
    number = ledger.next_number(db, "RST", date)
    with db.tx():
        if method == "kredit":
            lines = [(ledger.PERSEDIAAN, total, 0), (ledger.UTANG_USAHA, 0, total)]
        else:
            lines = [(ledger.PERSEDIAAN, total, 0), (pay_acc, 0, total)]
        jid = ledger.post_journal(
            db, date, f"Restok barang {number} — {payload.get('supplier') or 'Supplier'}",
            lines, source="restock", ref=number, user_id=(user or {}).get("id"), locked=True,
        )
        cur = db.execute(
            "INSERT INTO restocks(number,date,biz_date,supplier,total,method,note,journal_id,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (number, date, date[:10], payload.get("supplier") or "", total, method,
             payload.get("note"), jid, now_str()),
        )
        rid = cur.lastrowid
        for row in clean:
            db.execute(
                "INSERT INTO restock_items(restock_id,product_id,name,qty,cost,subtotal) VALUES(?,?,?,?,?,?)",
                (rid, row["product"]["id"], row["product"]["name"], row["qty"], row["cost"], row["subtotal"]),
            )
            stock_move(db, row["product"], "masuk", row["qty"], row["cost"], number,
                       "Restok barang", (user or {}).get("id"))
            db.execute("UPDATE products SET hpp=? WHERE id=?", (row["cost"], row["product"]["id"]))
        if method == "kredit":
            db.execute(
                "INSERT INTO payables(supplier,date,due_date,amount,paid,note,restock_id,created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (payload.get("supplier") or "", date, payload.get("due_date") or date, total, 0,
                 payload.get("note"), rid, now_str()),
            )
    return db.one("SELECT * FROM restocks WHERE id=?", (rid,))


def pay_payable(db, payable_id: int, amount: int, method: str = "tunai",
                date: str | None = None, note: str = "", user: dict | None = None) -> dict:
    pay = db.one("SELECT * FROM payables WHERE id=?", (payable_id,))
    if not pay:
        raise ValueError("Utang tidak ditemukan")
    amount = to_int(amount)
    remaining = to_int(pay["amount"]) - to_int(pay["paid"])
    if amount <= 0 or amount > remaining:
        raise ValueError("Nominal pembayaran tidak valid")
    date = (date or now_str())[:19]
    with db.tx():
        jid = ledger.post_journal(
            db, date, f"Pembayaran utang ke {pay['supplier']}", [
                (ledger.UTANG_USAHA, amount, 0),
                (METHOD_ACCOUNT.get(method, ledger.KAS_TUNAI), 0, amount),
            ], source="payable_payment", user_id=(user or {}).get("id"), locked=True,
        )
        db.execute(
            "INSERT INTO payable_payments(payable_id,date,biz_date,amount,method,note,journal_id,created_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (payable_id, date, date[:10], amount, method, note, jid, now_str()),
        )
        db.execute("UPDATE payables SET paid=? WHERE id=?", (to_int(pay["paid"]) + amount, payable_id))
    return {"ok": True}


def low_stock(db, limit: float | None = None) -> list[dict]:
    rows = db.query(
        "SELECT p.*, u.name AS unit_name FROM products p LEFT JOIN units u ON u.id=p.unit_id "
        "WHERE p.type='barang' AND p.active=1 ORDER BY p.stock ASC, p.name"
    )
    out = []
    for r in rows:
        threshold = to_float(r["min_stock"], 2)
        if limit is not None:
            threshold = min(threshold, limit)
        if to_float(r["stock"]) < threshold:
            out.append(r)
    return out


def stock_moves(db, product_id: int | None = None, date_from: str | None = None,
                date_to: str | None = None) -> list[dict]:
    sql = "SELECT * FROM stock_moves WHERE 1=1"
    params = []
    if product_id:
        sql += " AND product_id=?"
        params.append(product_id)
    if date_from:
        sql += " AND biz_date >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND biz_date <= ?"
        params.append(date_to)
    sql += " ORDER BY date DESC, id DESC LIMIT 500"
    return db.query(sql, params)


# --------------------------------------------------------------------------
# Deposit PPOB (isi saldo pulsa / listrik)
# --------------------------------------------------------------------------
def create_deposit(db, payload: dict, user: dict | None = None) -> dict:
    amount = to_int(payload.get("amount"))
    if amount <= 0:
        raise ValueError("Nominal deposit tidak valid")
    direction = (payload.get("direction") or "IN").upper()
    method = payload.get("method") or "tunai"
    if method in ("qris", "bank"):
        cash_acc = ledger.KAS_QRIS
    elif method == "kredit":
        cash_acc = ledger.UTANG_USAHA
    else:
        cash_acc = ledger.KAS_TUNAI
    date = (valid_date(payload.get("date"), "Tanggal setoran") or now_str())[:19]
    # Penarikan deposit tidak boleh melebihi saldo deposit yang tercatat,
    # dan setoran tunai harus ada uangnya di kas.
    if direction == "OUT":
        saldo_dep = ledger.cash_balance(db, ledger.DEPOSIT_PPOB)
        if amount > saldo_dep:
            raise ValueError(
                f"Saldo deposit PPOB tidak cukup: tersedia {fmt_rp(saldo_dep)}, "
                f"diminta {fmt_rp(amount)}"
            )
    elif method not in ("kredit",):
        saldo_kas = ledger.cash_balance(db, cash_acc)
        if amount > saldo_kas:
            nama = {"1-100": "kas tunai", "1-101": "saldo QRIS"}.get(cash_acc, "saldo kas")
            raise ValueError(
                f"Saldo {nama} tidak cukup untuk setoran: tersedia {fmt_rp(saldo_kas)}"
            )
    number = ledger.next_number(db, "STM", date)
    with db.tx():
        if direction == "IN":
            lines = [(ledger.DEPOSIT_PPOB, amount, 0), (cash_acc, 0, amount)]
            desc = f"Setoran deposit PPOB {number}"
        else:
            lines = [(cash_acc, amount, 0), (ledger.DEPOSIT_PPOB, 0, amount)]
            desc = f"Penarikan deposit PPOB {number}"
        jid = ledger.post_journal(db, date, desc, lines, source="deposit", ref=number,
                                  user_id=(user or {}).get("id"), locked=True)
        cur = db.execute(
            "INSERT INTO deposits(date,biz_date,account_code,amount,direction,method,note,journal_id,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (date, date[:10], ledger.DEPOSIT_PPOB, amount, direction, method, payload.get("note"), jid, now_str()),
        )
    return db.one("SELECT * FROM deposits WHERE id=?", (cur.lastrowid,))
