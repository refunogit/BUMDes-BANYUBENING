"""Jurnal umum double-entry & laporan keuangan."""
from __future__ import annotations

from .money import to_int
from .timeutil import now_str, parse_dt

# Kode akun penting
KAS_TUNAI = "1-100"
KAS_QRIS = "1-101"
PIUTANG = "1-110"
PERSEDIAAN = "1-120"
DEPOSIT_PPOB = "1-130"
UTANG_USAHA = "2-100"
UTANG_PPH = "2-110"
UTANG_PADES = "2-120"
UTANG_GAJI = "2-130"
MODAL_DESA = "3-100"
LABA_DITAHAN = "3-120"
LABA_BERJALAN = "3-900"
PENDAPATAN_LAIN = "4-180"
BEBAN_PPH = "7-100"
BEBAN_PADES = "7-110"


# --------------------------------------------------------------------------
# Penomoran dokumen
# --------------------------------------------------------------------------
def next_number(db, kind: str, date: str | None = None) -> str:
    """Buat nomor dokumen berurutan.

    kind: JU (jurnal), TRX (penjualan), INV (invoice), KAS (pengeluaran),
    RST (restok), GJI (slip gaji), STM (setoran), BYR (pembayaran).
    """
    biz = (date or now_str())[:10]
    ymd = biz.replace("-", "")
    year = biz[:4]
    patterns = {
        "JU": (f"JU/{year}/%", f"JU/{year}/", 4),
        "TRX": (f"TRX-{ymd}-%", f"TRX-{ymd}-", 4),
        "INV": (f"INV/{year}/%", f"INV/{year}/", 4),
        "KAS": (f"KAS/{year}/%", f"KAS/{year}/", 4),
        "RST": (f"RST/{year}/%", f"RST/{year}/", 4),
        "GJI": (f"GJI/{year}/%", f"GJI/{year}/", 4),
        "STM": (f"STM/{year}/%", f"STM/{year}/", 4),
        "BYR": (f"BYR/{year}/%", f"BYR/{year}/", 4),
        "NTA": (f"NTA/{year}/%", f"NTA/{year}/", 4),
        "SFT": (f"SFT/{ymd}-%", f"SFT-{ymd}-", 4),
    }
    like, prefix, width = patterns.get(kind, (f"{kind}-{ymd}-%", f"{kind}-{ymd}-", 4))
    if kind in ("JU", "INV", "KAS", "RST", "GJI", "STM", "BYR", "NTA"):
        rows = db.query(
            "SELECT number FROM journals WHERE number LIKE ? "
            "UNION SELECT number FROM invoices WHERE number LIKE ? "
            "UNION SELECT number FROM expenses WHERE number LIKE ? "
            "UNION SELECT number FROM restocks WHERE number LIKE ? "
            "UNION SELECT number FROM payrolls WHERE number LIKE ?",
            (like, like, like, like, like),
        )
        numbers = [r["number"] for r in rows if r["number"]]
    else:
        numbers = [r["number"] for r in db.query(f"SELECT number FROM sales WHERE number LIKE ?", (like,))] if kind == "TRX" else []
    seq = 0
    for num in numbers:
        try:
            tail = num.rsplit("-", 1)[-1] if kind == "TRX" else num.rsplit("/", 1)[-1]
            seq = max(seq, int(tail))
        except (ValueError, IndexError):
            continue

    # Pencatat urutan tersendiri membuat penomoran atomik: nilai diambil dan
    # dinaikkan dalam satu transaksi, jadi dua permintaan bersamaan tidak
    # mungkin menerima nomor yang sama. MAX+1 tetap dipakai sebagai lantai
    # agar data lama / impor manual tidak tertimpa.
    key = f"seq:{kind}:{ymd if kind == 'TRX' else year}"

    def _ambil_dan_naikkan() -> int:
        row = db.one("SELECT value FROM app_state WHERE key=?", (key,))
        last = int(row["value"]) if row and str(row["value"]).isdigit() else 0
        nxt = max(seq, last) + 1
        db.execute(
            "INSERT INTO app_state(key,value) VALUES(?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(nxt)),
        )
        return nxt

    # Baca-naikkan-tulis harus satu paket atomik, kalau tidak dua permintaan
    # bersamaan bisa membaca nilai yang sama dan menerima nomor kembar.
    try:
        if getattr(db, "_tx_depth", 0) > 0:
            # sudah berada di dalam transaksi pemanggil
            nxt = _ambil_dan_naikkan()
        else:
            with db.tx():
                nxt = _ambil_dan_naikkan()
    except Exception:
        # database sangat lama tanpa tabel app_state → jatuh ke MAX+1
        nxt = seq + 1
    return f"{prefix}{nxt:0{width}d}"


# --------------------------------------------------------------------------
# Posting jurnal
# --------------------------------------------------------------------------
def post_journal(db, date: str, description: str, lines: list[tuple[str, int, int]],
                 source: str = "manual", ref: str = "", user_id: int | None = None,
                 number: str | None = None, locked: bool = False,
                 memo_map: dict | None = None) -> int:
    """Posting jurnal seimbang. lines = [(akun, debit, kredit), ...] -> journal id."""
    clean = [(code, to_int(dr), to_int(cr)) for code, dr, cr in lines if code]
    clean = [x for x in clean if x[1] or x[2]]
    if not clean:
        raise ValueError("Jurnal kosong")
    total_d = sum(x[1] for x in clean)
    total_k = sum(x[2] for x in clean)
    if total_d != total_k:
        raise ValueError(f"Jurnal tidak seimbang: debit {total_d} != kredit {total_k}")
    date = (date or now_str())[:19]
    biz = date[:10]
    number = number or next_number(db, "JU", biz)
    cur = db.execute(
        "INSERT INTO journals(number,date,biz_date,description,ref,source,user_id,locked,created_at) "
        "VALUES(?,?,?,?,?,?,?,?,?)",
        (number, date, biz, description, ref, source, user_id, 1 if locked else 0, now_str()),
    )
    jid = cur.lastrowid
    for code, dr, cr in clean:
        db.execute(
            "INSERT INTO journal_lines(journal_id,account_code,memo,debit,credit) VALUES(?,?,?,?,?)",
            (jid, code, (memo_map or {}).get(code, description), dr, cr),
        )
    return jid


def delete_journal(db, journal_id: int | None):
    if journal_id:
        db.execute("DELETE FROM journal_lines WHERE journal_id=?", (journal_id,))
        db.execute("DELETE FROM journals WHERE id=?", (journal_id,))


def account_map(db) -> dict:
    return {a["code"]: a for a in db.query("SELECT * FROM accounts")}


def signed_balance(raw: int, normal: str) -> int:
    return raw if normal == "D" else -raw


def balances(db, date_from: str | None = None, date_to: str | None = None,
             accounts: list[dict] | None = None) -> dict[str, dict]:
    """Saldo tiap akun (debit-credit mentah + saldo bertanda sesuai normal)."""
    amap = {a["code"]: a for a in (accounts or db.query("SELECT * FROM accounts"))}
    sql = ("SELECT account_code, SUM(debit) AS d, SUM(credit) AS k FROM journal_lines "
           "JOIN journals ON journals.id = journal_lines.journal_id WHERE 1=1")
    params: list = []
    if date_from:
        sql += " AND journals.biz_date >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND journals.biz_date <= ?"
        params.append(date_to)
    sql += " GROUP BY account_code"
    out = {}
    for row in db.query(sql, params):
        acc = amap.get(row["account_code"])
        if not acc:
            continue
        raw = to_int(row["d"]) - to_int(row["k"])
        out[row["account_code"]] = {
            "code": row["account_code"],
            "name": acc["name"],
            "type": acc["type"],
            "normal": acc["normal"],
            "debit": to_int(row["d"]),
            "credit": to_int(row["k"]),
            "balance": raw if acc["normal"] == "D" else -raw,
            "raw": raw,
        }
    return out


def account_balances(db, date_to: str | None = None) -> dict[str, int]:
    """Saldo (sesuai arah normal) per akun sampai tanggal tertentu."""
    out = {}
    for code, row in balances(db, None, date_to).items():
        out[code] = row["balance"]
    return out


def cash_balance(db, account_code: str, date_to: str | None = None) -> int:
    acc = db.one("SELECT * FROM accounts WHERE code=?", (account_code,))
    if not acc:
        return 0
    sql = ("SELECT SUM(journal_lines.debit - journal_lines.credit) FROM journal_lines "
           "JOIN journals ON journals.id = journal_lines.journal_id WHERE account_code=?")
    params: list = [account_code]
    if date_to:
        sql += " AND journals.biz_date <= ?"
        params.append(date_to)
    raw = to_int(db.scalar(sql, params, 0))
    return raw if acc["normal"] == "D" else -raw


def trial_balance(db, date_from: str | None = None, date_to: str | None = None) -> dict:
    amap = db.query("SELECT * FROM accounts ORDER BY sort, code")
    bal = balances(db, date_from, date_to)
    rows = []
    for acc in amap:
        b = bal.get(acc["code"])
        net = 0
        if b:
            net = b["raw"]  # debit-credit
        debit = net if net > 0 else 0
        credit = -net if net < 0 else 0
        rows.append({
            "code": acc["code"],
            "name": acc["name"],
            "type": acc["type"],
            "debit": debit,
            "credit": credit,
            "balance": net if acc["normal"] == "D" else -net,
        })
    return {
        "rows": rows,
        "total_debit": sum(r["debit"] for r in rows),
        "total_credit": sum(r["credit"] for r in rows),
        "date_from": date_from,
        "date_to": date_to,
    }


def income_statement(db, date_from: str, date_to: str) -> dict:
    amap = {a["code"]: a for a in db.query("SELECT * FROM accounts")}
    bal = balances(db, date_from, date_to, list(amap.values()))
    pendapatan, beban, hpp = [], [], []
    for code, row in sorted(bal.items(), key=lambda kv: amap[kv[0]]["sort"]):
        acc = amap[code]
        amount = row["balance"]
        if acc["type"] == "pendapatan":
            # akun kontra (normal D mis. diskon) mengurangi pendapatan
            pendapatan.append({"code": code, "name": acc["name"],
                               "amount": abs(amount), "contra": acc["normal"] == "D"})
        elif acc["type"] == "beban":
            cat = "hpp" if f"5-" == code[:2] else ("pph" if code.startswith("7-") else "operasional")
            entry = {"code": code, "name": acc["name"], "amount": abs(amount), "category": cat}
            if cat == "hpp":
                hpp.append(entry)
            else:
                beban.append(entry)
    total_pendapatan_bruto = sum(p["amount"] for p in pendapatan if not p["contra"])
    total_kontra = sum(p["amount"] for p in pendapatan if p["contra"])
    pendapatan_neto = total_pendapatan_bruto - total_kontra
    total_hpp = sum(h["amount"] for h in hpp)
    laba_kotor = pendapatan_neto - total_hpp
    total_beban_op = sum(b["amount"] for b in beban if b["category"] == "operasional")
    total_beban_non_op = sum(b["amount"] for b in beban if b["category"] == "pph")
    laba_operasional = laba_kotor - total_beban_op
    laba_bersih = laba_operasional - total_beban_non_op
    return {
        "date_from": date_from, "date_to": date_to,
        "pendapatan": pendapatan, "hpp": hpp, "beban": beban,
        "total_pendapatan_bruto": total_pendapatan_bruto,
        "total_kontra": total_kontra,
        "total_pendapatan": pendapatan_neto,
        "total_hpp": total_hpp,
        "laba_kotor": laba_kotor,
        "total_beban_operasional": total_beban_op,
        "laba_operasional": laba_operasional,
        "beban_non_operasional": [b for b in beban if b["category"] == "pph"],
        "total_beban_non_operasional": total_beban_non_op,
        "laba_bersih": laba_bersih,
    }


def _is_contra(acc) -> bool:
    return acc["normal"] != ("D" if acc["type"] in ("aset", "beban") else "K")


def balance_sheet(db, date_to: str) -> dict:
    amap = {a["code"]: a for a in db.query("SELECT * FROM accounts ORDER BY sort, code")}
    bal = balances(db, None, date_to, list(amap.values()))
    aset_k = aset_d = kew_k = kew_d = ek_k = ek_d = 0
    aset, kewajiban, ekuitas = [], [], []
    for code, acc in amap.items():
        row = bal.get(code)
        net = row["raw"] if row else 0  # debit - credit
        t = acc["type"]
        if t == "aset":
            if net > 0:
                aset_d += net
            elif net < 0:
                aset_k += -net
            if net:
                aset.append({"code": code, "name": acc["name"], "amount": abs(net)})
        elif t == "kewajiban":
            if net < 0:
                kew_k += -net
            elif net > 0:
                kew_d += net
            if net:
                kewajiban.append({"code": code, "name": acc["name"], "amount": abs(net)})
        elif t == "ekuitas":
            if net < 0:
                ek_k += -net
            elif net > 0:
                ek_d += net
            if net:
                ekuitas.append({"code": code, "name": acc["name"], "amount": abs(net)})
    total_aset = aset_d - aset_k
    total_kewajiban = kew_k - kew_d
    total_ekuitas = ek_k - ek_d
    # laba berjalan sejak awal tahun (pendapatan - beban tahun berjalan)
    year_start = f"{date_to[:4]}-01-01"
    prev_acc = {}
    for code, acc in amap.items():
        if acc["type"] in ("pendapatan", "beban"):
            raw = (bal.get(code) or {}).get("raw", 0)
            prev_acc[code] = raw
    laba_berjalan = 0
    for code, acc in amap.items():
        raw = prev_acc.get(code, 0)
        if acc["type"] == "pendapatan":
            laba_berjalan += -raw if acc["normal"] == "K" else -raw
        elif acc["type"] == "beban":
            laba_berjalan -= raw
    # hitung ulang lebih eksplisit: pendapatan (K) -> -raw; beban (D) -> -raw
    laba_berjalan = 0
    for code, acc in amap.items():
        raw = prev_acc.get(code, 0)
        if acc["type"] == "pendapatan":
            laba_berjalan += -raw
        elif acc["type"] == "beban":
            laba_berjalan += -raw
    if abs(laba_berjalan) > 0:
        ekuitas.append({"code": "3-900", "name": "Laba Tahun Berjalan", "amount": laba_berjalan})
        total_ekuitas += laba_berjalan
    total_pasiva = total_kewajiban + total_ekuitas
    return {
        "date_to": date_to,
        "aset": aset, "kewajiban": kewajiban, "ekuitas": ekuitas,
        "total_aset": total_aset,
        "total_kewajiban": total_kewajiban,
        "total_ekuitas": total_ekuitas,
        "total_pasiva": total_pasiva,
        "laba_berjalan": laba_berjalan,
        "balance_ok": total_aset == total_pasiva,
        "selisih": total_aset - total_pasiva,
    }


def cash_accounts(db) -> list[dict]:
    return db.query("SELECT * FROM accounts WHERE is_cash=1 ORDER BY sort")


def cash_flow(db, date_from: str, date_to: str) -> dict:
    """Laporan arus kas metode langsung dari mutasi akun kas/bank."""
    cash = cash_accounts(db)
    cash_codes = [c["code"] for c in cash]
    qmarks = ",".join("?" * len(cash_codes)) or "''"
    rows = db.query(
        f"SELECT journals.id, journals.biz_date, journals.description, journals.source, "
        f"journal_lines.account_code, journal_lines.debit, journal_lines.credit "
        f"FROM journal_lines JOIN journals ON journals.id=journal_lines.journal_id "
        f"WHERE journal_lines.account_code IN ({qmarks}) "
        f"AND journals.biz_date BETWEEN ? AND ? ORDER BY journals.biz_date, journals.id",
        (*cash_codes, date_from, date_to),
    )
    alldata = db.query(
        f"SELECT journal_id, account_code, SUM(debit) d, SUM(credit) k FROM journal_lines "
        f"GROUP BY journal_id, account_code"
    )
    per_journal: dict[int, list] = {}
    for r in alldata:
        per_journal.setdefault(r["journal_id"], []).append(r)

    op_in = op_out = inv_in = inv_out = fin_in = fin_out = 0
    details = {"operasi": {"masuk": [], "keluar": []},
               "investasi": {"masuk": [], "keluar": []},
               "pendanaan": {"masuk": [], "keluar": []}}
    for row in rows:
        amount = to_int(row["debit"]) - to_int(row["credit"])
        if amount == 0:
            continue
        other = [r for r in per_journal.get(row["id"], [])
                 if r["account_code"] not in cash_codes]
        non_cash = [r for r in other if r["account_code"]]
        cat = "operasi"
        if len(non_cash) == 1:
            code = non_cash[0]["account_code"]
            if code.startswith("1-14") or code.startswith("1-15") or code.startswith("1-13") or code.startswith("1-12"):
                cat = "investasi"
            elif code.startswith("2-1") or code.startswith("3-1"):
                cat = "pendanaan"
        elif len(non_cash) > 1 and all(r["account_code"].startswith(("2-", "3-")) for r in non_cash):
            cat = "pendanaan"
        elif len(non_cash) > 1 and all(not r["account_code"].startswith(("4-", "5-", "6-", "7-")) for r in non_cash):
            cat = "investasi"
        label = row["description"] or row["source"]
        if amount > 0:
            details[cat]["masuk"].append({"date": row["biz_date"], "desc": label, "amount": amount})
            if cat == "operasi":
                op_in += amount
            elif cat == "investasi":
                inv_in += amount
            else:
                fin_in += amount
        else:
            amt = -amount
            details[cat]["keluar"].append({"date": row["biz_date"], "desc": label, "amount": amt})
            if cat == "operasi":
                op_out += amt
            elif cat == "investasi":
                inv_out += amt
            else:
                fin_out += amt
    opening = sum(cash_balance(db, c["code"], _day_before(date_from)) for c in cash)
    net_op = op_in - op_out
    net_inv = inv_in - inv_out
    net_fin = fin_in - fin_out
    net_change = net_op + net_inv + net_fin
    closing = opening + net_change
    return {
        "date_from": date_from, "date_to": date_to,
        "saldo_awal": opening,
        "operasi": {"masuk": op_in, "keluar": op_out, "neto": net_op},
        "investasi": {"masuk": inv_in, "keluar": inv_out, "neto": net_inv},
        "pendanaan": {"masuk": fin_in, "keluar": fin_out, "neto": net_fin},
        "kenaikan": net_change,
        "saldo_akhir": closing,
        "details": details,
        "cash_accounts": cash,
    }


def _day_before(date_str: str) -> str:
    from datetime import date, timedelta
    y, m, d = map(int, date_str.split("-"))
    return (date(y, m, d) - timedelta(days=1)).isoformat()


def equity_statement(db, date_from: str, date_to: str) -> dict:
    amap = {a["code"]: a for a in db.query("SELECT * FROM accounts")}
    opening_bal = balances(db, None, _day_before(date_from), list(amap.values()))
    period_bal = balances(db, date_from, date_to, list(amap.values()))
    inc = income_statement(db, date_from, date_to)

    rows = []
    total_opening = total_add = total_reduce = total_closing = 0
    for code, acc in amap.items():
        if acc["type"] != "ekuitas":
            continue
        o = (opening_bal.get(code) or {}).get("balance", 0)
        p = (period_bal.get(code) or {}).get("balance", 0)
        if not o and not p:
            continue
        # modal: penambahan; prive: pengurangan (normal D)
        add = p if acc["normal"] == "K" and p > 0 else 0
        reduce = -p if p < 0 else 0
        rows.append({"code": code, "name": acc["name"], "opening": o,
                     "add": add, "reduce": reduce, "closing": o + p})
        total_opening += o
        total_add += add
        total_reduce += reduce
        total_closing += o + p
    # laba periode berjalan masuk ekuitas
    laba = inc["laba_bersih"]
    return {
        "date_from": date_from, "date_to": date_to,
        "rows": rows,
        "laba_berjalan": laba,
        "total_opening": total_opening,
        "total_add": total_add,
        "total_reduce": total_reduce,
        "total_closing": total_closing + laba,
        "income": inc,
    }


def ledger_entries(db, account_code: str, date_from: str | None = None,
                   date_to: str | None = None) -> dict:
    sql = ("SELECT journals.id AS jid, journals.number, journals.biz_date, journals.description, "
           "journals.source, journal_lines.debit, journal_lines.credit, journal_lines.memo "
           "FROM journal_lines JOIN journals ON journals.id=journal_lines.journal_id "
           "WHERE journal_lines.account_code=?")
    params: list = [account_code]
    if date_from:
        sql += " AND journals.biz_date >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND journals.biz_date <= ?"
        params.append(date_to)
    sql += " ORDER BY journals.biz_date, journals.id, journal_lines.id"
    rows = db.query(sql, params)
    opening = 0
    if date_from:
        acc = db.one("SELECT normal FROM accounts WHERE code=?", (account_code,))
        raw = to_int(db.scalar(
            "SELECT SUM(journal_lines.debit - journal_lines.credit) FROM journal_lines "
            "JOIN journals ON journals.id=journal_lines.journal_id "
            "WHERE journal_lines.account_code=? AND journals.biz_date < ?",
            (account_code, date_from), 0))
        opening = raw if acc and acc["normal"] == "D" else -raw
    acc = db.one("SELECT * FROM accounts WHERE code=?", (account_code,))
    running = opening
    for r in rows:
        net = to_int(r["debit"]) - to_int(r["credit"])
        running += net if acc and acc["normal"] == "D" else -net
        r["balance"] = running
    return {"account": acc, "opening": opening, "rows": rows, "closing": running}
