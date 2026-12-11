"""Tutup buku (bulanan & tahunan), pajak PPh final 0,5%, bagi hasil desa."""
from __future__ import annotations

import json

from . import ledger
from .money import to_int
from .timeutil import month_bounds, now, now_str, period_label, prev_month, year_bounds


# --------------------------------------------------------------------------
# Tutup buku bulanan
# --------------------------------------------------------------------------
def month_summary(db, year: int, month: int) -> dict:
    start, end = month_bounds(year, month)
    sales = db.one(
        "SELECT COUNT(*) n, COALESCE(SUM(omzet),0) omzet, COALESCE(SUM(total),0) total, "
        "COALESCE(SUM(cogs),0) hpp FROM sales WHERE biz_date BETWEEN ? AND ? AND voided=0",
        (start, end),
    )
    payments = db.query(
        "SELECT payment, COUNT(*) n, SUM(total) total FROM sales "
        "WHERE biz_date BETWEEN ? AND ? AND voided=0 GROUP BY payment", (start, end))
    expenses = to_int(db.scalar(
        "SELECT SUM(amount) FROM expenses WHERE biz_date BETWEEN ? AND ?", (start, end), 0))
    payroll = to_int(db.scalar(
        "SELECT SUM(total) FROM payrolls WHERE biz_date BETWEEN ? AND ?", (start, end), 0))
    inc = ledger.income_statement(db, start, end)
    cash = ledger.cash_balance(db, ledger.KAS_TUNAI, end)
    qris = ledger.cash_balance(db, ledger.KAS_QRIS, end)
    recv = to_int(db.scalar(
        "SELECT SUM(amount - paid_total) FROM receivables WHERE status IN ('BELUM_LUNAS','SEBAGIAN') "
        "AND substr(created_at,1,10) <= ?", (end,), 0))
    return {
        "period": f"{year:04d}-{month:02d}",
        "label": period_label(f"{year:04d}-{month:02d}"),
        "date_from": start, "date_to": end,
        "sale_count": to_int((sales or {}).get("n")),
        "omzet": to_int((sales or {}).get("omzet")),
        "hpp": to_int((sales or {}).get("hpp")),
        "total_transaksi": to_int((sales or {}).get("total")),
        "payments": payments,
        "expenses": expenses,
        "payroll": payroll,
        "laba_bersih": inc["laba_bersih"],
        "kas_tunai": cash, "kas_qris": qris, "piutang": recv,
        "income": {
            "total_pendapatan": inc["total_pendapatan"],
            "total_hpp": inc["total_hpp"],
            "total_beban_operasional": inc["total_beban_operasional"],
            "laba_bersih": inc["laba_bersih"],
        },
    }


def close_month(db, year: int, month: int, user: dict | None = None) -> dict:
    period = f"{year:04d}-{month:02d}"
    if db.one("SELECT id FROM closings WHERE period=? AND type='bulanan'", (period,)):
        raise ValueError(f"Periode {period_label(period)} sudah ditutup")
    summary = month_summary(db, year, month)
    with db.tx():
        db.execute(
            "INSERT INTO closings(period,type,closed_at,summary,created_by) VALUES(?,?,?,?,?)",
            (period, "bulanan", now_str(), json.dumps(summary), (user or {}).get("id")),
        )
        db.execute("INSERT INTO app_state(key,value) VALUES('last_close',?) "
                   "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (period,))
    return summary


def run_auto_close(db, settings: dict, user: dict | None = None) -> list[dict]:
    """Tutup buku otomatis.

    - Bulanan: dijalankan pada akhir bulan 23:59 WIB (atau tgl 1 untuk bulan lalu
      bila aplikasi baru dibuka setelah tengah malam).
    - Tahunan: dijalankan pada akhir Desember 23:59 WIB → 00:00 WIB 1 Januari
      (pajak PPh Final, PADes, dan cadangan kas BUMDes).
    """
    if not settings.get("auto_close"):
        return []
    done = []
    n = now()
    # bulanan: bulan lalu yang belum ditutup (berlaku tgl 1 maupun pemakaian normal)
    py, pm = (prev_month(n).year, prev_month(n).month) if n.day == 1 else (n.year, n.month)
    if n.day == 1 or (n.hour == 23 and n.minute >= 59):
        period = f"{py:04d}-{pm:02d}"
        exists = db.one("SELECT id FROM closings WHERE period=? AND type='bulanan'", (period,))
        if not exists:
            done.append(close_month(db, py, pm, user))
        if pm == 12:
            if not db.one("SELECT id FROM taxes WHERE year=?", (py,)):
                done.append(close_year(db, py, settings, user))
    return done


# --------------------------------------------------------------------------
# Tutup buku tahunan: PPh Final 0,5%, PADes, Kas BUMDes
# --------------------------------------------------------------------------
def year_summary(db, year: int) -> dict:
    start, end = year_bounds(year)
    omzet = to_int(db.scalar(
        "SELECT SUM(omzet) FROM sales WHERE biz_date BETWEEN ? AND ? AND voided=0", (start, end), 0))
    cash = to_int(db.scalar(
        "SELECT SUM(omzet) FROM sales WHERE biz_date BETWEEN ? AND ? AND voided=0 AND payment<>'bon'",
        (start, end), 0))
    inc = ledger.income_statement(db, start, end)
    return {"year": year, "omzet": omzet, "omzet_kas": cash, "laba_kotor": inc["laba_kotor"],
            "laba_bersih": inc["laba_bersih"], "income": inc}


def compute_tax(db, settings: dict, year: int) -> dict:
    summary = year_summary(db, year)
    close_ts = now_str()
    existing = db.one("SELECT * FROM taxes WHERE year=?", (year,))
    if existing:
        return dict(existing, **{"period_label": f"Tahun Buku {year}"})
    omzet = summary["omzet"]
    pph_rate = float(settings.get("pph_rate", 0.5))
    pph_amount = int(round(omzet * pph_rate / 100.0))
    mode = settings.get("pades_mode", "persen")
    base = omzet
    if mode == "kas":
        base = summary["omzet_kas"]
    if mode == "nominal":
        pades = to_int(settings.get("pades_nominal", 100000))
    else:
        pades = int(round(base * float(settings.get("pades_rate", 10.0)) / 100.0))
    kas_rate = float(settings.get("kas_bumdes_rate", 8.0))
    net_before = summary["laba_bersih"]
    net_after = net_before - pph_amount - pades
    kas_amount = max(0, int(round(omzet * kas_rate / 100.0)))
    with db.tx():
        # Periksa ulang di dalam transaksi: dua permintaan yang datang
        # hampir bersamaan tidak boleh sama-sama membuat jurnal pajak.
        again = db.one("SELECT * FROM taxes WHERE year=?", (year,))
        if again:
            return dict(again, **{"period_label": f"Tahun Buku {year}"})
        cur = db.execute(
            "INSERT INTO taxes(year,omzet,pph_rate,pph_amount,pades_mode,pades_rate,pades_nominal,"
            "pades_amount,kas_bumdes_rate,kas_bumdes_amount,net_before_tax,net_profit,status,"
            "cash_realized,note,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (year, omzet, pph_rate, pph_amount, mode, float(settings.get("pades_rate", 10.0)),
             to_int(settings.get("pades_nominal", 100000)), pades, kas_rate, kas_amount,
             net_before, net_after, "FINAL", summary["omzet_kas"],
             f"Dihitung otomatis saat tutup buku {close_ts[:16]}", now_str()),
        )
        tid = cur.lastrowid
        # Jurnal PPh Final
        lines_pph = [(ledger.BEBAN_PPH, pph_amount, 0), (ledger.UTANG_PPH, 0, pph_amount)]
        jid = ledger.post_journal(
            db, f"{year}-12-31 23:59:00", f"PPh Final UMKM 0,5% tahun {year} (omzet)", lines_pph,
            source="tax", ref=f"PPh/{year}", locked=True,
        )
        # Jurnal PADes
        if pades:
            ledger.post_journal(
                db, f"{year}-12-31 23:59:00", f"Bagi hasil Desa (PADes) tahun {year}", [
                    (ledger.BEBAN_PADES, pades, 0), (ledger.UTANG_PADES, 0, pades),
                ], source="tax", ref=f"PADes/{year}", locked=True,
            )
        # Jurnal cadangan kas BUMDes: alokasi laba (bukan beban) -> Laba Ditahan ke Cadangan
        if kas_amount:
            ledger.post_journal(
                db, f"{year}-12-31 23:59:00", f"Cadangan Kas BUMDes {kas_rate:g}% tahun {year}", [
                    (ledger.LABA_DITAHAN, kas_amount, 0), ("3-121", 0, kas_amount),
                ], source="tax", ref=f"Kas/{year}", locked=True,
            )
        db.execute("UPDATE taxes SET journal_id=? WHERE id=?", (jid, tid))
    return get_tax(db, year)


def get_tax(db, year: int) -> dict | None:
    row = db.one("SELECT * FROM taxes WHERE year=?", (year,))
    if row:
        row["period_label"] = f"Tahun Buku {row['year']}"
    return row


def close_year(db, year: int, settings: dict, user: dict | None = None) -> dict:
    if db.one("SELECT id FROM taxes WHERE year=?", (year,)):
        raise ValueError(f"Tahun buku {year} sudah ditutup")
    tax = compute_tax(db, settings, year)
    with db.tx():
        db.execute(
            "INSERT INTO closings(period,type,closed_at,summary,created_by) VALUES(?,?,?,?,?)",
            (str(year), "tahunan", now_str(), json.dumps(tax), (user or {}).get("id")),
        )
    return tax


def pay_tax(db, year: int, kind: str, amount: int, method: str = "tunai",
            date: str | None = None, note: str = "", user: dict | None = None) -> dict:
    tax = db.one("SELECT * FROM taxes WHERE year=?", (year,))
    if not tax:
        raise ValueError("Tutup buku tahunan belum dilakukan")
    amount = to_int(amount)
    if amount <= 0:
        raise ValueError("Nominal tidak valid")
    account = ledger.UTANG_PPH if kind == "pph" else ledger.UTANG_PADES
    date = (date or now_str())[:19]
    cash_acc = ledger.KAS_QRIS if method in ("qris", "bank") else ledger.KAS_TUNAI
    label = "PPh Final" if kind == "pph" else "Bagi Hasil Desa (PADes)"
    with db.tx():
        jid = ledger.post_journal(
            db, date, f"Setor {label} tahun {year}", [
                (account, amount, 0), (cash_acc, 0, amount),
            ], source="tax_payment", ref=f"{kind.upper()}/{year}", user_id=(user or {}).get("id"), locked=True,
        )
        db.execute(
            "INSERT INTO tax_payments(tax_id,kind,date,biz_date,amount,method,note,journal_id,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (tax["id"], kind, date, date[:10], amount, method, note, jid, now_str()),
        )
    return {"ok": True, "journal_id": jid, "payments": tax_payments(db, tax["id"])}


def tax_payments(db, tax_id: int) -> list[dict]:
    return db.query("SELECT * FROM tax_payments WHERE tax_id=? ORDER BY id", (tax_id,))


def tax_outstanding(db, year: int) -> dict:
    tax = get_tax(db, year)
    if not tax:
        return {"pph": 0, "pades": 0, "pph_paid": 0, "pades_paid": 0}
    rows = tax_payments(db, tax["id"])
    pph_paid = sum(to_int(r["amount"]) for r in rows if r["kind"] == "pph")
    pades_paid = sum(to_int(r["amount"]) for r in rows if r["kind"] == "pades")
    return {
        "pph": to_int(tax["pph_amount"]), "pades": to_int(tax["pades_amount"]),
        "pph_paid": pph_paid, "pades_paid": pades_paid,
        "pph_outstanding": max(0, to_int(tax["pph_amount"]) - pph_paid),
        "pades_outstanding": max(0, to_int(tax["pades_amount"]) - pades_paid),
    }


def closings(db) -> list[dict]:
    rows = db.query("SELECT * FROM closings ORDER BY id DESC")
    for r in rows:
        try:
            r["summary"] = json.loads(r.get("summary") or "{}")
        except (TypeError, ValueError):
            r["summary"] = {}
    return rows
