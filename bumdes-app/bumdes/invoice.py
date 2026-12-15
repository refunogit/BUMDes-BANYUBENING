"""Invoice tagihan Pemdes: buat, ubah, PDF, cetak."""
from __future__ import annotations

import json

from . import ledger
from .money import to_float, to_int
from .timeutil import now_str

STATUS_LABEL = {"unpaid": "Unpaid", "paid": "Paid", "partial": "Partially Paid", "void": "Void"}


def next_invoice_number(db, date: str) -> str:
    return ledger.next_number(db, "INV", date)


def save_invoice(db, payload: dict, user: dict | None = None) -> dict:
    inv_id = to_int(payload.get("id")) or None
    date = (payload.get("date") or now_str())[:10]
    items = payload.get("items") or []
    if not items:
        raise ValueError("Item invoice kosong")
    total = 0
    clean_items = []
    for i, it in enumerate(items, start=1):
        qty = to_float(it.get("qty"), 1) or 1
        price = to_int(it.get("price"))
        subtotal = int(round(qty * price))
        clean_items.append({
            "code": it.get("code") or "",
            "name": it.get("name") or f"Item {i}",
            "qty": qty,
            "unit_label": it.get("unit_label") or "",
            "price": price,
            "total": subtotal,
        })
        total += subtotal
    if not inv_id:
        number = payload.get("number") or next_invoice_number(db, date)
    else:
        existing = db.one("SELECT * FROM invoices WHERE id=?", (inv_id,))
        if not existing:
            raise ValueError("Invoice tidak ditemukan")
        number = existing["number"]

    customer_id = to_int(payload.get("customer_id")) or None
    customer = db.one("SELECT * FROM customers WHERE id=?", (customer_id,)) if customer_id else None
    due_date = payload.get("due_date") or date
    with db.tx():
        if inv_id:
            db.execute(
                "UPDATE invoices SET customer_id=?,recipient=?,up=?,address=?,date=?,biz_date=?,due_date=?,"
                "title=?,total=?,balance=?,notes=?,terms=?,signed_by=?,meta=?,updated_at=? WHERE id=?",
                (customer_id, payload.get("recipient") or (customer or {}).get("name") or "Pemerintah Desa Plipir",
                 payload.get("up") or (customer or {}).get("up") or "", payload.get("address") or (customer or {}).get("address") or "",
                 date, date, due_date, payload.get("title") or "INVOICE", total,
                 max(0, total - to_int(db.one("SELECT paid_total FROM invoices WHERE id=?", (inv_id,))["paid_total"])),
                 payload.get("notes"), payload.get("terms"), payload.get("signed_by"),
                 json.dumps(payload.get("meta") or {}), now_str(), inv_id),
            )
            db.execute("DELETE FROM invoice_items WHERE invoice_id=?", (inv_id,))
            invoice_id = inv_id
        else:
            cur = db.execute(
                "INSERT INTO invoices(number,customer_id,recipient,up,address,date,biz_date,due_date,status,"
                "title,total,paid_total,balance,notes,terms,sale_ids,signed_by,meta,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (number, customer_id, payload.get("recipient") or (customer or {}).get("name") or "Pemerintah Desa Plipir",
                 payload.get("up") or (customer or {}).get("up") or "", payload.get("address") or (customer or {}).get("address") or "",
                 date, date, due_date, "unpaid", payload.get("title") or "INVOICE",
                 total, 0, total, payload.get("notes"), payload.get("terms"),
                 json.dumps(payload.get("sale_ids") or []), payload.get("signed_by"),
                 json.dumps(payload.get("meta") or {}), now_str(), now_str()),
            )
            invoice_id = cur.lastrowid
        for it in clean_items:
            db.execute(
                "INSERT INTO invoice_items(invoice_id,code,name,qty,unit_label,price,total) VALUES(?,?,?,?,?,?,?)",
                (invoice_id, it["code"], it["name"], it["qty"], it["unit_label"], it["price"], it["total"]),
            )
    return get_invoice(db, invoice_id)


def get_invoice(db, invoice_id: int) -> dict | None:
    inv = db.one("SELECT * FROM invoices WHERE id=?", (invoice_id,))
    if not inv:
        return None
    inv["items"] = db.query("SELECT * FROM invoice_items WHERE invoice_id=? ORDER BY id", (invoice_id,))
    inv["status_label"] = STATUS_LABEL.get(inv["status"], inv["status"])
    try:
        inv["meta"] = json.loads(inv.get("meta") or "{}")
    except (TypeError, ValueError):
        inv["meta"] = {}
    return inv


def build_invoice_from_receivables(db, customer_id: int, date: str, due_date: str) -> dict:
    """Ambil semua tagihan BON yang belum diinvoice untuk dijadikan draft invoice."""
    rows = db.query(
        "SELECT s.id, s.number, s.date, s.total, s.note, r.id AS rid "
        "FROM receivables r JOIN sales s ON s.id=r.sale_id "
        "WHERE r.customer_id=? AND r.status IN ('BELUM_LUNAS','SEBAGIAN') AND s.voided=0 "
        "AND s.id NOT IN (SELECT DISTINCT scr.id FROM (SELECT number FROM invoice_items) ii "
        "JOIN sales scr ON scr.number=ii.number) ORDER BY s.date",
        (customer_id,),
    )
    items = []
    for r in rows:
        detail = db.one(
            "SELECT GROUP_CONCAT(si.name, ', ') AS names, COUNT(*) AS n FROM sale_items si WHERE si.sale_id=?",
            (r["id"],),
        )
        items.append({
            "code": r["number"],
            "name": (detail or {}).get("names") or "Transaksi BON",
            "qty": 1,
            "unit_label": "tagihan",
            "price": to_int(r["total"]),
            "total": to_int(r["total"]),
            "sale_id": r["id"],
        })
    return {"items": items, "date": date, "due_date": due_date}


def invoice_rows(db) -> list[dict]:
    rows = db.query(
        "SELECT i.*, (SELECT COUNT(*) FROM invoice_items WHERE invoice_id=i.id) AS item_count "
        "FROM invoices i ORDER BY i.date DESC, i.id DESC"
    )
    for r in rows:
        r["status_label"] = STATUS_LABEL.get(r["status"], r["status"])
    return rows
