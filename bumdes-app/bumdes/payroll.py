"""Slip gaji pengurus: data karyawan, payroll, jurnal otomatis."""
from __future__ import annotations

import json

from . import ledger
from .money import to_int
from .timeutil import now_str, period_label

INCOME_TAX_ACCOUNT = "6-100"


def create_employee(db, payload: dict) -> dict:
    cur = db.execute(
        "INSERT INTO employees(name,position,base_salary,tunjangan,potongan,phone,bank_account,active,created_at) "
        "VALUES(?,?,?,?,?,?,?,?,?)",
        ((payload.get("name") or "").strip(), payload.get("position") or "",
         to_int(payload.get("base_salary"), 500000), to_int(payload.get("tunjangan")),
         to_int(payload.get("potongan")), payload.get("phone"), payload.get("bank_account"),
         1 if payload.get("active", 1) else 0, now_str()),
    )
    return db.one("SELECT * FROM employees WHERE id=?", (cur.lastrowid,))


def update_employee(db, emp_id: int, payload: dict) -> dict:
    existing = db.one("SELECT * FROM employees WHERE id=?", (emp_id,))
    if not existing:
        raise ValueError("Karyawan tidak ditemukan")
    db.execute(
        "UPDATE employees SET name=?,position=?,base_salary=?,tunjangan=?,potongan=?,phone=?,"
        "bank_account=?,active=? WHERE id=?",
        (payload.get("name", existing["name"]), payload.get("position", existing["position"]),
         to_int(payload.get("base_salary", existing["base_salary"])),
         to_int(payload.get("tunjangan", existing["tunjangan"])),
         to_int(payload.get("potongan", existing["potongan"])),
         payload.get("phone", existing["phone"]), payload.get("bank_account", existing["bank_account"]),
         1 if payload.get("active", existing["active"]) else 0, emp_id),
    )
    return db.one("SELECT * FROM employees WHERE id=?", (emp_id,))


def create_payroll(db, payload: dict, user: dict | None = None) -> dict:
    emp = db.one("SELECT * FROM employees WHERE id=?", (to_int(payload.get("employee_id")),))
    if not emp:
        raise ValueError("Karyawan tidak ditemukan")
    period = payload.get("period") or now_str()[:7]
    if db.one("SELECT id FROM payrolls WHERE employee_id=? AND period=?", (emp["id"], period)):
        raise ValueError(f"Slip gaji periode {period_label(period)} untuk {emp['name']} sudah ada")
    base = to_int(payload.get("base_salary"), to_int(emp["base_salary"]))
    tunjangan = to_int(payload.get("tunjangan"), to_int(emp["tunjangan"]))
    potongan = to_int(payload.get("potongan"), to_int(emp["potongan"]))
    total = base + tunjangan - potongan
    date = (payload.get("date") or now_str())[:19]
    number = ledger.next_number(db, "GJI", date)
    meta = payload.get("meta") or {}
    status = payload.get("status") or "DIBUAT"
    with db.tx():
        cur = db.execute(
            "INSERT INTO payrolls(number,employee_id,employee_name,position,period,date,biz_date,"
            "base_salary,tunjangan,potongan,total,status,journal_id,note,meta,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (number, emp["id"], emp["name"], emp["position"], period, date, date[:10],
             base, tunjangan - 0, potongan, total, status, None, payload.get("note"),
             json.dumps(meta), now_str()),
        )
        pid = cur.lastrowid
        jid = post_payroll_journal(db, db.one("SELECT * FROM payrolls WHERE id=?", (pid,)), user)
        db.execute("UPDATE payrolls SET journal_id=? WHERE id=?", (jid, pid))
    return get_payroll(db, pid)


def post_payroll_journal(db, payroll: dict, user: dict | None = None) -> int | None:
    total = to_int(payroll["total"])
    if total <= 0:
        return None
    amount_gross = to_int(payroll["base_salary"]) + to_int(payroll["tunjangan"])
    potongan = to_int(payroll["potongan"])
    lines = [(INCOME_TAX_ACCOUNT, amount_gross, 0)]
    if potongan:
        lines.append(("2-190", 0, potongan))
    lines.append((ledger.UTANG_GAJI, 0, total))
    return ledger.post_journal(
        db, payroll["date"], f"Slip gaji {payroll['employee_name']} periode {period_label(payroll['period'])}",
        lines, source="payroll", ref=payroll["number"], user_id=(user or {}).get("id"), locked=True,
    )


def pay_payroll(db, payroll_id: int, method: str = "tunai", date: str | None = None,
                user: dict | None = None) -> dict:
    payroll = db.one("SELECT * FROM payrolls WHERE id=?", (payroll_id,))
    if not payroll:
        raise ValueError("Slip gaji tidak ditemukan")
    if payroll["status"] == "DIBAYAR":
        raise ValueError("Slip gaji sudah dibayar")
    date = (date or now_str())[:19]
    cash_acc = ledger.KAS_QRIS if method in ("qris", "bank") else ledger.KAS_TUNAI
    with db.tx():
        jid = ledger.post_journal(
            db, date, f"Pembayaran gaji {payroll['employee_name']} ({period_label(payroll['period'])})", [
                (ledger.UTANG_GAJI, to_int(payroll["total"]), 0),
                (cash_acc, 0, to_int(payroll["total"])),
            ], source="payroll_payment", ref=payroll["number"], user_id=(user or {}).get("id"), locked=True,
        )
        db.execute("UPDATE payrolls SET status='DIBAYAR', paid_at=?, note=COALESCE(note,'') WHERE id=?",
                   (date, payroll_id))
    return get_payroll(db, payroll_id)


def get_payroll(db, payroll_id: int) -> dict | None:
    row = db.one("SELECT * FROM payrolls WHERE id=?", (payroll_id,))
    if row:
        try:
            row["meta"] = json.loads(row.get("meta") or "{}")
        except (TypeError, ValueError):
            row["meta"] = {}
        row["period_label"] = period_label(row["period"])
    return row


def payroll_rows(db, period: str | None = None) -> list[dict]:
    sql = "SELECT * FROM payrolls WHERE 1=1"
    params = []
    if period:
        sql += " AND period=?"
        params.append(period)
    sql += " ORDER BY date DESC, id DESC"
    rows = db.query(sql, params)
    for r in rows:
        r["period_label"] = period_label(r["period"])
    return rows
