"""API RPC untuk antarmuka web (JSON over HTTP, localhost)."""
from __future__ import annotations

import base64
import csv
import io
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

from . import cash, closing, demo, excel_export, invoice as inv_mod, ledger, payroll as payroll_mod, receipt, sales
from .bootstrap import backup_daily
from .catalog import (calc_banner, calc_pln, create_product, get_unit, next_product_code,
                      unit_no_code, update_product)
from .config import ASSETS_DIR, BACKUP_DIR, DATA_DIR, UPLOAD_DIR, get_settings, save_settings
from .db import get_db
from .money import fmt_rp, round_up_500, terbilang, to_float, to_int
from .pdf_base import CONTENT_W, F4, PAGE_H, PAGE_W, make_doc, n as num_fmt, rp as rp_fmt
from . import pdf_invoice, pdf_reports
from .receipt import preview_png, print_sale
from .security import hash_password, verify_password
from .thermal import list_printers, queue_job, send_raw
from .timeutil import (BULAN, HARI, add_months, hari_tanggal, in_operational_hours, month_bounds,
                       now, now_str, parse_dt, period_label, prev_month, today_str, year_bounds)


EXPORT_DIR = DATA_DIR / "exports"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR = DATA_DIR / "previews"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
STRUK_DIR = DATA_DIR / "struk"
STRUK_DIR.mkdir(parents=True, exist_ok=True)


class ApiError(Exception):
    def __init__(self, message: str, code: int = 400):
        super().__init__(message)
        self.message = message
        self.code = code


def require(params: dict, *keys):
    for k in keys:
        if params.get(k) in (None, ""):
            raise ApiError(f"Field '{k}' wajib diisi")


def json_loads(value, default=None):
    from .money import as_dict
    return as_dict(value, default or {})


def file_url(path: str | Path) -> str:
    """URL relatif untuk file yang berada dalam DATA_DIR."""
    p = Path(path).resolve()
    try:
        rel = p.relative_to(DATA_DIR.resolve())
    except ValueError:
        return ""
    return "/files/" + str(rel).replace(os.sep, "/")


def export_path(name: str) -> Path:
    safe = "".join(c for c in name if c.isalnum() or c in "-_.").strip(".")
    return EXPORT_DIR / f"{now().strftime('%Y%m%d-%H%M%S')}-{safe}"


# =========================================================================
class API:
    def __init__(self):
        self._db = get_db()
        self.methods = {}
        for name in dir(self):
            if not name.startswith("_"):
                self.methods[name] = getattr(self, name)
        self.methods.pop("db", None)

    # ------------------------------------------------------------------
    # Utilitas internal
    # ------------------------------------------------------------------
    @property
    def db(self):
        """Selalu ambil koneksi aktif (bisa berubah setelah demo_reset)."""
        try:
            if getattr(self._db, "conn", None) is None:
                self._db = get_db()
        except Exception:
            self._db = get_db()
        return self._db

    @db.setter
    def db(self, value):
        self._db = value

    def settings(self) -> dict:
        return get_settings(self.db)

    def user(self, user: dict | None) -> dict:
        return user or {"id": None, "name": "Sistem", "username": "system"}

    def dispatch(self, method: str, params: dict, user: dict | None) -> dict:
        fn = self.methods.get(method)
        if not fn:
            raise ApiError(f"Metode '{method}' tidak dikenal", 404)
        result = fn(params or {}, user)
        return result if result is not None else {}

    def _nav_counts(self) -> dict:
        low = len(self._low_stock())
        recv = to_int(self.db.scalar(
            "SELECT SUM(amount-paid_total) FROM receivables WHERE status IN ('BELUM_LUNAS','SEBAGIAN')", (), 0))
        unpaid_inv = to_int(self.db.scalar(
            "SELECT COUNT(*) FROM invoices WHERE status IN ('unpaid','partial')", (), 0))
        return {"low_stock": low, "receivables": recv, "unpaid_invoices": unpaid_inv}

    def _media(self) -> dict:
        s = self.settings()
        def url(key):
            v = s.get(key) or ""
            return file_url(v) if v else ""
        return {
            "logo": url("logo_path"),
            "logo_pln": url("logo_pln_path"),
            "invoice_logo": url("invoice_logo_path"),
            "stempel": url("stempel_path"),
            "qris": url("qris_path"),
        }

    def _low_stock(self):
        from . import cash as cash_mod
        return cash_mod.low_stock(self.db)

    def _cash_snapshot(self) -> dict:
        return {
            "kas_tunai": ledger.cash_balance(self.db, ledger.KAS_TUNAI),
            "kas_qris": ledger.cash_balance(self.db, ledger.KAS_QRIS),
            "deposit_ppob": ledger.cash_balance(self.db, ledger.DEPOSIT_PPOB),
        }

    def _log(self, user, action, detail=""):
        self.db.execute(
            "INSERT INTO audit_log(ts,user_id,username,action,detail) VALUES(?,?,?,?,?)",
            (now_str(), (user or {}).get("id"), (user or {}).get("username"), action, str(detail)[:500]))
        self.db.commit()

    # ==================================================================
    # Sesi & bootstrap
    # ==================================================================
    SESSION_IDLE_MINUTES = 12 * 60      # sesi kedaluwarsa setelah 12 jam tanpa aktivitas

    def _purge_sessions(self):
        """Hapus sesi yang menganggur terlalu lama (idle timeout) + sesi yatim."""
        try:
            self.db.execute("DELETE FROM sessions WHERE last_seen IS NULL OR "
                            "datetime(last_seen) < datetime('now','localtime', ?)",
                            (f"-{self.SESSION_IDLE_MINUTES} minutes",))
            self.db.execute("DELETE FROM sessions WHERE user_id NOT IN (SELECT id FROM users WHERE is_active=1)")
            self.db.commit()
        except Exception:
            pass

    def login(self, p, user):
        username = (p.get("username") or "").strip().lower()
        password = p.get("password") or ""
        row = self.db.one("SELECT * FROM users WHERE lower(username)=? AND is_active=1", (username,))
        if not row or not verify_password(password, row["password_hash"]):
            # catat percobaan gagal agar terlihat di audit log
            self.db.execute("INSERT INTO audit_log(ts,user_id,username,action,detail) VALUES(?,?,?,?,?)",
                            (now_str(), None, username or "?", "login_gagal", "Password salah"))
            self.db.commit()
            raise ApiError("Username atau password salah", 401)
        import secrets
        self._purge_sessions()
        token = secrets.token_urlsafe(32)
        ts = now_str()
        self.db.execute("INSERT INTO sessions(token,user_id,created_at,last_seen) VALUES(?,?,?,?)",
                        (token, row["id"], ts, ts))
        self.db.execute("UPDATE users SET last_login=? WHERE id=?", (ts, row["id"]))
        self.db.commit()
        self._log(row, "login", "Login aplikasi")
        return {"token": token, "user": self._public_user(row), "settings": self.settings(),
                "bootstrap": self.bootstrap({}, row)}

    def _public_user(self, row):
        return {k: row[k] for k in ("id", "username", "name", "role", "last_login")} if row else None

    def logout(self, p, user):
        token = p.get("token")
        if token:
            self.db.execute("DELETE FROM sessions WHERE token=?", (token,))
            self.db.commit()
            if user:
                self._log(user, "logout", "Keluar aplikasi")
        return {"ok": True}

    def me(self, p, user):
        if not user:
            raise ApiError("Belum login", 401)
        return {"user": self._public_user(user)}

    def session_check(self, p, user):
        if not user:
            raise ApiError("Sesi berakhir", 401)
        self.db.execute("UPDATE sessions SET last_seen=? WHERE user_id=?", (now_str(), user["id"]))
        self.db.commit()
        return {"ok": True}

    def bootstrap(self, p, user):
        if not user:
            raise ApiError("Sesi berakhir. Silakan login kembali.", 401)
        settings = self.settings()
        n = now()
        tzname = settings.get("zona_waktu", "WIB")
        closed_periods = [r["period"] for r in self.db.query("SELECT period FROM closings")]
        shift = self.db.one("SELECT * FROM shifts WHERE status='OPEN' ORDER BY id DESC LIMIT 1")
        return {
            "app": {"name": settings.get("nama_aplikasi"), "version": "1.0.0",
                    "platform": platform.system(), "offline": True},
            "settings": settings,
            "user": self._public_user(user),
            "server_time": n.isoformat(),
            "server_date": n.strftime("%Y-%m-%d"),
            "server_clock": n.strftime("%d/%m/%Y %H:%M:%S"),
            "clock_label": f"{hari_tanggal()}, {n.strftime('%H:%M:%S')} {tzname}",
            "operational": {
                "open": settings.get("jam_buka", "08:00"), "close": settings.get("jam_tutup", "15:00"),
                "is_open": in_operational_hours(n, settings.get("jam_buka", "08:00"), settings.get("jam_tutup", "15:00")),
            },
            "cash": self._cash_snapshot(),
            "counts": self._nav_counts(),
            "closed_periods": closed_periods,
            "shift": shift,
            "printers": list_printers(),
            "units": self.units({}, user)["units"],
            "accounts": self.accounts({}, user)["accounts"],
            "notifications": self.notifications({}, user),
            "media": self._media(),
        }

    def dashboard(self, p, user):
        from . import cash as cash_mod
        db = self.db
        today = today_str()
        settings = self.settings()
        start, end = month_bounds(now().year, now().month)
        today_row = db.one(
            "SELECT COUNT(*) n, COALESCE(SUM(total),0) total, COALESCE(SUM(omzet),0) omzet, "
            "COALESCE(SUM(cogs),0) cogs FROM sales WHERE biz_date=? AND voided=0", (today,))
        month_row = db.one(
            "SELECT COUNT(*) n, COALESCE(SUM(total),0) total, COALESCE(SUM(omzet),0) omzet, "
            "COALESCE(SUM(cogs),0) cogs FROM sales WHERE biz_date BETWEEN ? AND ? AND voided=0",
            (start, end))
        # Laba kotor = Σ(subtotal item − HPP item). Kolom `revenue` hanya berisi
        # margin untuk PLN/pulsa (bukan harga jual penuh), sehingga tidak bisa dipakai
        # apa adanya. subtotal − hpp×qty benar untuk retail, PLN, dan pulsa sekaligus.
        month_margin = db.one(
            "SELECT COALESCE(SUM(si.subtotal - si.hpp * si.qty),0) margin "
            "FROM sale_items si JOIN sales s ON s.id=si.sale_id "
            "WHERE s.biz_date BETWEEN ? AND ? AND s.voided=0", (start, end))
        piutang = to_int(db.scalar(
            "SELECT SUM(amount-paid_total) FROM receivables WHERE status IN ('BELUM_LUNAS','SEBAGIAN')", (), 0))
        cash_snap = self._cash_snapshot()

        # grafik bulanan per unit (12 bulan)
        months = []
        for i in range(11, -1, -1):
            y, m = add_months(now().year, now().month, -i)
            s, e = month_bounds(y, m)
            months.append({"period": f"{y}-{m:02d}", "label": f"{BULAN[m-1][:3]} {str(y)[2:]}",
                           "start": s, "end": e})
        unit_rows = db.query(
            "SELECT u.id, u.code, u.short_name, u.name, u.color FROM units u ORDER BY u.sort")
        series = {u["id"]: [] for u in unit_rows}
        for m in months:
            rows = db.query(
                "SELECT si.unit_id, COALESCE(SUM(si.revenue),0) amount FROM sale_items si "
                "JOIN sales s ON s.id=si.sale_id WHERE s.biz_date BETWEEN ? AND ? AND s.voided=0 "
                "GROUP BY si.unit_id", (m["start"], m["end"]))
            got = {r["unit_id"]: to_int(r["amount"]) for r in rows}
            for u in unit_rows:
                series[u["id"]].append(got.get(u["id"], 0))
        units_chart = [{"code": u["code"], "label": u["short_name"], "color": u["color"],
                        "data": series[u["id"]]} for u in unit_rows]
        low = cash_mod.low_stock(db)
        last = db.query(
            "SELECT * FROM sales WHERE biz_date=? AND voided=0 ORDER BY id DESC LIMIT 8", (today,))
        for s in last:
            s["status_label"] = sales.PAYMENT_STATUS.get(s["payment"], s["status"])
            s["time"] = parse_dt(s["date"]).strftime("%H:%M")
        payment_mix = db.query(
            "SELECT payment, COUNT(*) n, SUM(total) total FROM sales WHERE biz_date BETWEEN ? AND ? "
            "AND voided=0 GROUP BY payment", (start, end))
        return {
            "date": today,
            "date_label": hari_tanggal(),
            "today": {"count": to_int((today_row or {}).get("n")), "total": to_int((today_row or {}).get("total")),
                      "omzet": to_int((today_row or {}).get("omzet")),
                      "laba_kotor": to_int(db.scalar(
                          "SELECT COALESCE(SUM(si.subtotal - si.hpp * si.qty),0) FROM sale_items si "
                          "JOIN sales s ON s.id=si.sale_id WHERE s.biz_date=? AND s.voided=0", (today,), 0))},
            "month": {"count": to_int((month_row or {}).get("n")), "total": to_int((month_row or {}).get("total")),
                      "omzet": to_int((month_row or {}).get("omzet")),
                      "laba_kotor": to_int((month_margin or {}).get("margin"))},
            "kas": cash_snap,
            "piutang": piutang,
            "chart": {"months": [m["label"] for m in months], "units": units_chart,
                      "totals": [sum(u["data"][i] for u in units_chart) for i in range(12)]},
            "low_stock": low[:8],
            "low_stock_count": len(low),
            "last_sales": last,
            "payment_mix": payment_mix,
            "period_open": not any(c["period"] == f"{now().year:04d}-{now().month:02d}"
                                   for c in closing.closings(db) if c["type"] == "bulanan"),
            "cash_balance_total": cash_snap["kas_tunai"] + cash_snap["kas_qris"],
            "counts": self._nav_counts(),
            "operational": in_operational_hours(now(), settings.get("jam_buka", "08:00"),
                                                settings.get("jam_tutup", "15:00")),
        }

    def notifications(self, p, user):
        db = self.db
        low = self._low_stock()
        due = db.query(
            "SELECT i.*, (i.total - i.paid_total) AS sisa FROM invoices i "
            "WHERE i.status IN ('unpaid','partial') AND i.due_date <= ? ORDER BY i.due_date",
            ((now() + timedelta(days=7)).strftime("%Y-%m-%d"),))
        over = [d for d in due if d["due_date"] < today_str()]
        recv = to_int(db.scalar(
            "SELECT SUM(amount-paid_total) FROM receivables WHERE status IN ('BELUM_LUNAS','SEBAGIAN')", (), 0))
        last_close = db.one("SELECT * FROM closings WHERE type='bulanan' ORDER BY period DESC LIMIT 1")
        items = []
        for r in low:
            items.append({"type": "stok", "level": "danger",
                          "title": f"Stok menipis: {r['name']}",
                          "detail": f"Sisa {r['stock']:g} {r['unit_label'] or ''} — perlu restok",
                          "product_id": r["id"], "route": "#/produk"})
        for i in due:
            items.append({"type": "invoice", "level": "danger" if i["due_date"] < today_str() else "warning",
                          "title": f"Invoice {i['number']} jatuh tempo {i['due_date']}",
                          "detail": f"Sisa tagihan {fmt_rp(i['sisa'])} — {i['recipient']}",
                          "invoice_id": i["id"], "route": "#/invoice"})
        if recv:
            items.append({"type": "piutang", "level": "info",
                          "title": f"Total piutang BON {fmt_rp(recv)}",
                          "detail": "Buka Buku Piutang untuk rekap penagihan", "route": "#/piutang"})
        return {"items": items, "count": len(items), "low_stock": len(low),
                "overdue": len(over), "last_close": last_close}

    # ==================================================================
    # Pengaturan
    # ==================================================================
    def settings_get(self, p, user):
        return {"settings": self.settings(), "cash": self._cash_snapshot(), "media": self._media()}

    def settings_update(self, p, user):
        payload = p.get("settings") or p
        allowed = set(get_settings(self.db).keys()) | {
            "nama_bumdes", "subjudul_bumdes", "alamat_bumdes", "telp_bumdes", "email_bumdes",
            "website_bumdes", "nama_ketua", "jabatan_ketua", "nama_bendahara", "jabatan_bendahara",
            "nama_sekretaris", "jabatan_sekretaris", "jam_buka", "jam_tutup", "printer_name",
            "printer_width", "printer_auto", "footer_struk", "footer_struk_pln", "kebijakan_retur",
            "tarif_banner_m2", "tarif_banner_desain", "tarif_banner_mataayam", "tarif_fotocopy",
            "admin_bank_listrik", "biaya_layanan_listrik", "margin_pulsa", "pph_rate",
            "pades_mode", "pades_rate", "pades_nominal", "kas_bumdes_rate", "invoice_terms",
            "invoice_rekening", "invoice_notes", "qris_enabled", "qris_merchant", "qris_nmid",
            "slip_gaji_pokok", "theme", "auto_close", "show_logo_struk", "show_logo_pln_struk",
            "desa", "kecamatan",
            "kabupaten", "provinsi", "kode_pos", "zona_waktu", "seed_demo",
        }
        clean = {k: v for k, v in payload.items() if k in allowed}
        for numeric in ("tarif_banner_m2", "tarif_banner_desain", "tarif_banner_mataayam",
                        "admin_bank_listrik", "biaya_layanan_listrik", "margin_pulsa",
                        "pades_nominal", "slip_gaji_pokok", "printer_width"):
            if numeric in clean:
                clean[numeric] = to_int(clean[numeric])
        for flt in ("pph_rate", "pades_rate", "kas_bumdes_rate"):
            if flt in clean:
                clean[flt] = to_float(clean[flt])
        save_settings(self.db, clean)
        self.db.commit()
        self._log(user, "settings_update", ", ".join(clean.keys()))
        return {"ok": True, "settings": self.settings(), "media": self._media()}

    # Tanda tangan berkas (magic bytes) yang diizinkan; isi berkas harus
    # cocok dengan tipenya, bukan hanya mengandalkan klaim MIME dari browser.
    IMAGE_SIGNATURES = (
        (b"\x89PNG\r\n\x1a\n", ".png"),
        (b"\xff\xd8\xff", ".jpg"),
        (b"GIF87a", ".gif"),
        (b"GIF89a", ".gif"),
        (b"RIFF", ".webp"),          # RIFF....WEBP
    )

    def _detect_image(self, raw: bytes) -> str:
        """Tentukan ekstensi dari isi berkas. Tolak selain gambar raster."""
        if raw[:5] == b"RIFF" and raw[8:12] == b"WEBP":
            return ".webp"
        for sig, ext in self.IMAGE_SIGNATURES:
            if raw.startswith(sig):
                return ext
        # SVG tidak diterima: SVG dapat memuat <script> dan bila disajikan
        # dari origin yang sama akan menjadi stored XSS.
        if raw[:1] in (b"<", b" ") and b"<svg" in raw[:1024].lower():
            raise ApiError("Logo SVG tidak didukung karena alasan keamanan. "
                           "Silakan unggah PNG atau JPG.")
        raise ApiError("Berkas bukan gambar yang valid (PNG/JPG/GIF/WEBP)")

    def upload_asset(self, p, user):
        kind = p.get("kind") or "logo"
        data_url = p.get("data") or ""
        if "," not in data_url:
            raise ApiError("File tidak valid")
        header, b64 = data_url.split(",", 1)
        if not header.startswith("data:image/"):
            raise ApiError("Hanya berkas gambar yang dapat diunggah")
        try:
            raw = base64.b64decode(b64, validate=True)
        except Exception:
            raise ApiError("File tidak valid")
        if not raw:
            raise ApiError("File kosong")
        if len(raw) > 4 * 1024 * 1024:
            raise ApiError("Ukuran file maksimal 4MB")
        # ekstensi ditentukan oleh ISI berkas, bukan oleh klaim header
        ext = self._detect_image(raw)
        name = {"logo": "logo", "logo_pln": "logo-pln", "invoice_logo": "logo-invoice",
                "qris": "qris", "stempel": "stempel",
                "product": f"produk-{now().strftime('%Y%m%d%H%M%S')}"}.get(kind, "asset")
        path = UPLOAD_DIR / f"{name}{ext}"
        path.write_bytes(raw)
        if kind == "product":
            return {"ok": True, "path": str(path), "url": file_url(path)}
        key = {"logo": "logo_path", "logo_pln": "logo_pln_path", "invoice_logo": "invoice_logo_path",
               "qris": "qris_path", "stempel": "stempel_path"}.get(kind, "logo_path")
        save_settings(self.db, {key: str(path)})
        self.db.commit()
        return {"ok": True, "path": str(path), "url": file_url(path), "settings": self.settings(), "media": self._media()}

    def backups_list(self, p, user):
        """Daftar cadangan + verifikasi cepat + ukuran dalam KB (untuk UI)."""
        from .bootstrap import verify_copy
        from datetime import datetime as _dt
        files = []
        for f in sorted(BACKUP_DIR.glob("*.db"), key=lambda x: x.stat().st_mtime, reverse=True)[:30]:
            st = f.stat()
            files.append({
                "name": f.name,
                "size": st.st_size,
                "size_kb": round(st.st_size / 1024, 1),
                "time": st.st_mtime,
                "mtime": _dt.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "verified": verify_copy(f),
            })
        return {"files": files, "backups": files, "folder": str(BACKUP_DIR)}

    def backup_now(self, p, user):
        from .bootstrap import verify_copy
        target = BACKUP_DIR / f"backup-manual-{now().strftime('%Y%m%d-%H%M%S')}.db"
        self.db.checkpoint()
        shutil.copy2(self.db.path, target)
        if not verify_copy(target):
            target.unlink(missing_ok=True)
            raise ApiError("Backup gagal diverifikasi — coba lagi")
        self._log(user, "backup", f"Backup manual: {target.name}")
        return {"ok": True, "file": target.name,
                "size_kb": round(target.stat().st_size / 1024, 1)}

    def db_health(self, p, user):
        """Diagnosa kesehatan database: integritas, FK, indeks, ukuran."""
        from .schema import integrity_report
        rep = integrity_report(self.db)
        rep["health"] = self.db.health()
        rep["tables"] = to_int(self.db.scalar(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"))
        rep["indexes"] = to_int(self.db.scalar(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'"))
        # query plan untuk jalur panas — harus "SEARCH", bukan "SCAN"
        hot = {
            "receivables_status": "SELECT * FROM receivables WHERE status='BELUM_LUNAS'",
            "invoices_status": "SELECT * FROM invoices WHERE status='unpaid'",
        }
        plans = {}
        from .db import get_db as _g
        for k, q in hot.items():
            try:
                row = self.db.query("EXPLAIN QUERY PLAN " + q)[0]
                plans[k] = row.get("detail", "")
            except Exception:
                plans[k] = "-"
        rep["query_plans"] = plans
        return rep

    def db_vacuum(self, p, user):
        """Rapikan berkas DB (VACUUM) + checkpoint WAL."""
        self.db.checkpoint()
        self.db.commit()
        self.db.conn.execute("VACUUM")
        self.db.checkpoint()
        self._log(user, "db_vacuum", "VACUUM dijalankan")
        return {"ok": True, "health": self.db.health()}

    # ==================================================================
    # Master: unit, kategori, akun
    # ==================================================================
    def units(self, p, user):
        rows = self.db.query("SELECT * FROM units ORDER BY sort")
        for r in rows:
            r["product_count"] = to_int(self.db.scalar(
                "SELECT COUNT(*) FROM products WHERE unit_id=? AND active=1", (r["id"],), 0))
        return {"units": rows}

    def categories(self, p, user):
        unit_id = to_int(p.get("unit_id"))
        sql = "SELECT c.*, u.code AS unit_code FROM categories c JOIN units u ON u.id=c.unit_id"
        params = ()
        if unit_id:
            sql += " WHERE c.unit_id=?"
            params = (unit_id,)
        sql += " ORDER BY u.sort, c.sort, c.name"
        return {"categories": self.db.query(sql, params)}

    def category_save(self, p, user):
        name = (p.get("name") or "").strip()
        unit_id = to_int(p.get("unit_id"))
        if not name or not unit_id:
            raise ApiError("Nama kategori dan unit wajib diisi")
        if p.get("id"):
            self.db.execute("UPDATE categories SET name=?, unit_id=? WHERE id=?",
                            (name, unit_id, to_int(p["id"])))
        else:
            try:
                self.db.execute("INSERT INTO categories(unit_id,name) VALUES(?,?)", (unit_id, name))
            except Exception:
                raise ApiError("Kategori sudah ada untuk unit tersebut")
        self.db.commit()
        return {"ok": True}

    def category_delete(self, p, user):
        cid = to_int(p.get("id"))
        self.db.execute("UPDATE products SET category_id=NULL WHERE category_id=?", (cid,))
        self.db.execute("DELETE FROM categories WHERE id=?", (cid,))
        self.db.commit()
        return {"ok": True}

    def accounts(self, p, user):
        return {"accounts": self.db.query("SELECT * FROM accounts ORDER BY sort, code")}

    def next_code(self, p, user):
        unit = get_unit(self.db, p.get("unit_id") or p.get("unit_code"))
        return {"code": next_product_code(self.db, unit) if unit else None,
                "no_code": unit_no_code(unit)}

    # ==================================================================
    # Produk
    # ==================================================================
    def products(self, p, user):
        sql = ("SELECT p.*, u.name AS unit_name, u.code AS unit_code, u.color AS unit_color, "
               "c.name AS category_name FROM products p LEFT JOIN units u ON u.id=p.unit_id "
               "LEFT JOIN categories c ON c.id=p.category_id WHERE 1=1")
        params = []
        if p.get("unit_id"):
            sql += " AND p.unit_id=?"
            params.append(to_int(p["unit_id"]))
        if p.get("type"):
            sql += " AND p.type=?"
            params.append(p["type"])
        if p.get("q"):
            sql += " AND (lower(p.name) LIKE ? OR lower(p.code) LIKE ? OR p.barcode=?)"
            q = f"%{str(p['q']).lower()}%"
            params += [q, q, p["q"]]
        if p.get("active") in (0, 1, "0", "1"):
            sql += " AND p.active=?"
            params.append(to_int(p["active"]))
        sql += " ORDER BY u.sort, p.code COLLATE NOCASE, p.name"
        rows = self.db.query(sql, params)
        limit = to_int(p.get("limit"))
        if limit:
            rows = rows[:limit]
        for r in rows:
            if r.get("image"):
                r["image_url"] = file_url(r["image"]) if os.path.isabs(r["image"] or "") else r["image"]
            r["stock_low"] = bool(r["type"] == "barang" and to_float(r["stock"]) < to_float(r["min_stock"], 2))
        return {"products": rows, "count": len(rows)}

    def product_get(self, p, user):
        row = self.db.one("SELECT * FROM products WHERE id=?", (to_int(p.get("id")),))
        if not row:
            raise ApiError("Produk tidak ditemukan", 404)
        return {"product": row}

    def product_save(self, p, user):
        payload = p.get("product") or p
        try:
            if payload.get("id"):
                row = update_product(self.db, to_int(payload["id"]), payload, (user or {}).get("id"))
            else:
                row = create_product(self.db, payload, (user or {}).get("id"))
            self.db.commit()
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))
        self._log(user, "product_save", row["name"])
        return {"ok": True, "product": row}

    def product_delete(self, p, user):
        pid = to_int(p.get("id"))
        used = self.db.scalar("SELECT COUNT(*) FROM sale_items WHERE product_id=?", (pid,), 0)
        if used:
            self.db.execute("UPDATE products SET active=0 WHERE id=?", (pid,))
            self.db.commit()
            return {"ok": True, "deactivated": True}
        self.db.execute("DELETE FROM products WHERE id=?", (pid,))
        self.db.commit()
        return {"ok": True}

    def product_bulk_delete(self, p, user):
        ids = [to_int(i) for i in (p.get("ids") or p.get("product_ids") or [])]
        for pid in ids:
            used = self.db.scalar("SELECT COUNT(*) FROM sale_items WHERE product_id=?", (pid,), 0)
            if used:
                self.db.execute("UPDATE products SET active=0 WHERE id=?", (pid,))
            else:
                self.db.execute("DELETE FROM products WHERE id=?", (pid,))
        self.db.commit()
        return {"ok": True, "count": len(ids)}

    def product_adjust_stock(self, p, user):
        product = self.db.one("SELECT * FROM products WHERE id=?", (to_int(p.get("id")),))
        if not product:
            raise ApiError("Produk tidak ditemukan")
        qty = to_float(p.get("qty"))
        if qty == 0:
            raise ApiError("Qty tidak boleh 0")
        from .catalog import stock_move
        stock_move(self.db, product, p.get("type") or "koreksi", qty, to_int(p.get("cost")),
                   "ADJ", p.get("note") or "Penyesuaian stok", (user or {}).get("id"))
        self.db.commit()
        return {"ok": True}

    def product_export_xlsx(self, p, user):
        path = export_path("master-produk.xlsx")
        excel_export.xlsx_export_products(self.db, self.settings(), str(path))
        return {"ok": True, "file": str(path), "url": file_url(path), "name": path.name}

    def product_import_template(self, p, user):
        path = export_path("template-import-produk.xlsx")
        from openpyxl import Workbook
        from openpyxl.styles import Font
        from openpyxl.utils import get_column_letter
        wb = Workbook()
        ws = wb.active
        ws.title = "Import Produk"
        headers = ["Kode (opsional)", "Nama Produk", "Unit Usaha (kode)", "Kategori", "Tipe (barang/jasa)",
                   "HPP", "Harga Jual", "Stok", "Satuan"]
        ws.append(headers)
        for c in ws[1]:
            c.font = Font(bold=True)
        ws.append(["", "Contoh Produk ATK", "ATK", "Alat Tulis", "barang", 2000, 3000, 50, "pcs"])
        ws.append(["", "Contoh Jasa Fotocopy", "FOTOCPY", "Fotocopy", "jasa", 100, 300, 0, "lembar"])
        for i, w in enumerate([16, 34, 20, 20, 18, 12, 12, 8, 10], start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
        wb.save(path)
        return {"ok": True, "file": str(path), "url": file_url(path), "name": path.name}

    def product_import(self, p, user):
        data_url = p.get("data") or ""
        if "," not in data_url:
            raise ApiError("File tidak valid")
        from openpyxl import load_workbook
        raw = base64.b64decode(data_url.split(",", 1)[1])
        stream = io.BytesIO(raw)
        try:
            wb = load_workbook(stream, data_only=True)
        except Exception:
            raise ApiError("File bukan Excel (.xlsx) yang valid")
        ws = wb.active
        units = {u["code"]: u for u in self.db.query("SELECT * FROM units")}
        units_by_name = {u["name"].lower(): u for u in self.db.query("SELECT * FROM units")}
        created = updated = errors = 0
        err_list = []
        for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or not (row[1] or "").strip():
                continue
            code = (row[0] or "").strip()
            name = str(row[1]).strip()
            unit_key = str(row[2] or "").strip()
            unit = units.get(unit_key.upper()) or units_by_name.get(unit_key.lower())
            if not unit:
                errors += 1
                err_list.append(f"Baris {idx}: unit '{unit_key}' tidak dikenal")
                continue
            cat_name = str(row[3] or "").strip()
            cat = self.db.one("SELECT * FROM categories WHERE unit_id=? AND name=?",
                              (unit["id"], cat_name)) if cat_name else None
            if cat_name and not cat:
                self.db.conn.execute("INSERT INTO categories(unit_id,name) VALUES(?,?)",
                                     (unit["id"], cat_name))
                self.db.commit()
                cat = self.db.one("SELECT * FROM categories WHERE unit_id=? AND name=?",
                                  (unit["id"], cat_name))
            payload = {
                "code": code, "name": name, "unit_id": unit["id"],
                "category_id": cat["id"] if cat else None,
                "type": str(row[4] or "barang").strip().lower(),
                "hpp": to_int(row[5]), "price": to_int(row[6]), "stock": to_float(row[7]),
                "unit_label": str(row[8] or "pcs").strip(),
            }
            try:
                existing = None
                if code:
                    existing = self.db.one("SELECT * FROM products WHERE code=?", (code,))
                if not existing:
                    existing = self.db.one("SELECT * FROM products WHERE name=? AND unit_id=?",
                                           (name, unit["id"]))
                if existing:
                    payload["id"] = existing["id"]
                    update_product(self.db, existing["id"], payload, (user or {}).get("id"))
                    updated += 1
                else:
                    create_product(self.db, payload, (user or {}).get("id"))
                    created += 1
                self.db.commit()
            except Exception as exc:
                self.db.rollback()
                errors += 1
                err_list.append(f"Baris {idx}: {exc}")
        return {"ok": True, "created": created, "updated": updated, "errors": errors,
                "messages": err_list[:20]}

    # ==================================================================
    # Pelanggan & PLN
    # ==================================================================
    def customers(self, p, user):
        sql = ("SELECT c.*, COALESCE((SELECT SUM(r.amount-r.paid_total) FROM receivables r "
               "WHERE r.customer_id=c.id AND r.status IN ('BELUM_LUNAS','SEBAGIAN')),0) AS piutang, "
               "(SELECT COUNT(*) FROM sales s WHERE s.customer_id=c.id) AS sale_count "
               "FROM customers c WHERE 1=1")
        params = []
        if p.get("q"):
            sql += " AND (lower(c.name) LIKE ? OR lower(c.up) LIKE ?)"
            q = f"%{str(p['q']).lower()}%"
            params += [q, q]
        sql += " ORDER BY CASE c.type WHEN 'pemdes' THEN 0 WHEN 'sekolah' THEN 1 WHEN 'umum' THEN 9 ELSE 2 END, c.name"
        return {"customers": self.db.query(sql, params)}

    def customer_save(self, p, user):
        payload = p.get("customer") or p
        name = (payload.get("name") or "").strip()
        if not name:
            raise ApiError("Nama pelanggan wajib diisi")
        fields = (name, payload.get("type") or "umum", payload.get("up"), payload.get("address"),
                  payload.get("phone"), payload.get("email"), payload.get("notes"),
                  1 if payload.get("active", 1) else 0)
        if payload.get("id"):
            self.db.execute(
                "UPDATE customers SET name=?,type=?,up=?,address=?,phone=?,email=?,notes=?,active=? WHERE id=?",
                (*fields, to_int(payload["id"])))
            cid = to_int(payload["id"])
        else:
            cur = self.db.execute(
                "INSERT INTO customers(name,type,up,address,phone,email,notes,active,created_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)", (*fields, now_str()))
            cid = cur.lastrowid
        self.db.commit()
        return {"ok": True, "customer": self.db.one("SELECT * FROM customers WHERE id=?", (cid,))}

    def customer_delete(self, p, user):
        cid = to_int(p.get("id"))
        if self.db.scalar("SELECT COUNT(*) FROM receivables WHERE customer_id=? AND status IN ('BELUM_LUNAS','SEBAGIAN')", (cid,), 0):
            raise ApiError("Pelanggan masih memiliki piutang belum lunas")
        if self.db.scalar("SELECT COUNT(*) FROM sales WHERE customer_id=?", (cid,), 0):
            self.db.execute("UPDATE customers SET active=0 WHERE id=?", (cid,))
        else:
            self.db.execute("DELETE FROM customers WHERE id=?", (cid,))
        self.db.commit()
        return {"ok": True}

    def pln_customers(self, p, user):
        sql = "SELECT * FROM pln_customers WHERE 1=1"
        params = []
        if p.get("q"):
            sql += " AND (idpel LIKE ? OR lower(name) LIKE ?)"
            q = f"%{str(p['q']).lower()}%"
            params += [f"%{p['q']}%", q]
        sql += " ORDER BY name"
        rows = self.db.query(sql, params)
        for r in rows:
            r["last"] = self.db.one(
                "SELECT s.id, s.number, s.date, s.total FROM sale_items si JOIN sales s ON s.id=si.sale_id "
                "WHERE si.code=? ORDER BY s.id DESC LIMIT 1", (r["idpel"],))
        return {"customers": rows}

    def pln_save(self, p, user):
        payload = p.get("customer") or p
        idpel = (payload.get("idpel") or "").strip()
        name = (payload.get("name") or "").strip()
        if not idpel or not name:
            raise ApiError("IDPEL dan nama wajib diisi")
        if payload.get("id"):
            self.db.execute(
                "UPDATE pln_customers SET idpel=?,name=?,tarif=?,daya=?,address=?,active=?,notes=? WHERE id=?",
                (idpel, name, payload.get("tarif"), payload.get("daya"), payload.get("address"),
                 1 if payload.get("active", 1) else 0, payload.get("notes"), to_int(payload["id"])))
            pid = to_int(payload["id"])
        else:
            if self.db.one("SELECT id FROM pln_customers WHERE idpel=?", (idpel,)):
                raise ApiError("IDPEL sudah terdaftar")
            cur = self.db.execute(
                "INSERT INTO pln_customers(idpel,name,tarif,daya,address,active,notes,created_at) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (idpel, name, payload.get("tarif"), payload.get("daya"), payload.get("address"),
                 1 if payload.get("active", 1) else 0, payload.get("notes"), now_str()))
            pid = cur.lastrowid
        self.db.commit()
        return {"ok": True, "customer": self.db.one("SELECT * FROM pln_customers WHERE id=?", (pid,))}

    def pln_delete(self, p, user):
        self.db.execute("DELETE FROM pln_customers WHERE id=?", (to_int(p.get("id")),))
        self.db.commit()
        return {"ok": True}

    def pln_lookup(self, p, user):
        idpel = (p.get("idpel") or "").strip()
        row = self.db.one("SELECT * FROM pln_customers WHERE idpel=?", (idpel,))
        if not row:
            return {"found": False}
        last = self.db.one(
            "SELECT s.date, s.total, si.meta FROM sale_items si JOIN sales s ON s.id=si.sale_id "
            "WHERE si.code=? ORDER BY s.id DESC LIMIT 1", (idpel,))
        meta = json_loads((last or {}).get("meta"), {})
        return {"found": True, "customer": row, "last": last,
                "last_tagihan": to_int(meta.get("tagihan"))}

    # ==================================================================
    # Kalkulator
    # ==================================================================
    def calc_banner(self, p, user):
        return calc_banner(self.db, self.settings(), p.get("length", 0), p.get("width", 0),
                           p.get("unit", "cm"), bool(p.get("design")), p.get("mata_ayam", 0),
                           p.get("rate_m2"), p.get("rate_design"), p.get("rate_mata_ayam"))

    def calc_pln(self, p, user):
        calc = calc_pln(self.db, self.settings(), p.get("tagihan", 0), p.get("denda", 0),
                        p.get("admin"), p.get("layanan"))
        calc["terbilang"] = terbilang(calc["total"])
        return calc

    def calc_pulsa(self, p, user):
        settings = self.settings()
        hpp = to_int(p.get("hpp"))
        margin = to_int(p.get("margin"), to_int(settings.get("margin_pulsa", 2000)))
        price = to_int(p.get("price"), hpp + margin)
        return {"hpp": hpp, "margin": price - hpp, "price": price, "terbilang": terbilang(price)}

    # ==================================================================
    # Kasir & transaksi
    # ==================================================================
    def pos_products(self, p, user):
        res = self.products({"active": 1}, user)
        products = [r for r in res["products"]]
        # pelanggan untuk bon
        customers = self.db.query(
            "SELECT id,name,type,up,address FROM customers WHERE active=1 ORDER BY name")
        pln = self.db.query("SELECT * FROM pln_customers WHERE active=1 ORDER BY name")
        settings = self.settings()
        shift = self.db.one("SELECT * FROM shifts WHERE status='OPEN' ORDER BY id DESC LIMIT 1")
        return {"products": products, "customers": customers, "pln_customers": pln,
                "tarif": {k: settings.get(k) for k in (
                    "tarif_banner_m2", "tarif_banner_desain", "tarif_banner_mataayam",
                    "admin_bank_listrik", "biaya_layanan_listrik", "margin_pulsa", "tarif_fotocopy")},
                "shift": shift}

    def sale_create(self, p, user):
        # Kunci idempotensi: bila klien mengirim token yang sama dua kali
        # (klik ganda, jaringan ulang), transaksi kedua tidak boleh tercatat.
        token = (p.get("idempotency_key") or "").strip()[:64]
        if token:
            key = f"idem:sale:{token}"
            if self.db.one("SELECT value FROM app_state WHERE key=?", (key,)):
                last = self.db.scalar(
                    "SELECT id FROM sales WHERE idempotency_key=? ORDER BY id DESC LIMIT 1",
                    (token,))
                if last:
                    existing = self.db.one("SELECT * FROM sales WHERE id=?", (int(last),))
                    if existing:
                        existing["items"] = sales.get_sale_items(self.db, existing["id"])
                        return {"ok": True, "sale": existing, "duplicate": True}
        try:
            sale = sales.create_sale(self.db, self.settings(), p.get("sale") or p, user,
                                     idempotency_key=token)
            if token:
                self.db.execute(
                    "INSERT INTO app_state(key,value) VALUES(?,?) "
                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (f"idem:sale:{token}", str(sale.get("id") or "")))
                self.db.commit()
        except sales.SaleError as exc:
            self.db.rollback()
            raise ApiError(str(exc))
        except Exception as exc:
            self.db.rollback()
            raise ApiError(f"Gagal menyimpan transaksi: {exc}")
        self._log(user, "sale_create", f"{sale['number']} {fmt_rp(sale['total'])}")
        auto = to_int(self.settings().get("printer_auto"))
        printed = None
        if auto:
            try:
                printed = print_sale(self.db, self.settings(), sale["id"], user)
            except Exception as exc:
                printed = {"ok": False, "error": str(exc)}
        return {"ok": True, "sale": sale, "printed": printed}

    def sales(self, p, user):
        sql = ("SELECT s.*,(SELECT COUNT(*) FROM sale_items WHERE sale_id=s.id) AS item_count "
               "FROM sales s WHERE 1=1")
        params = []
        if p.get("date"):
            sql += " AND s.biz_date=?"
            params.append(p["date"])
        if p.get("date_from"):
            sql += " AND s.biz_date>=?"
            params.append(p["date_from"])
        if p.get("date_to"):
            sql += " AND s.biz_date<=?"
            params.append(p["date_to"])
        if p.get("payment"):
            sql += " AND s.payment=?"
            params.append(p["payment"])
        if p.get("kind"):
            sql += " AND s.kind=?"
            params.append(p["kind"])
        if p.get("q"):
            sql += " AND (s.number LIKE ? OR lower(s.customer_name) LIKE ?)"
            q = f"%{str(p['q']).lower()}%"
            params += [f"%{p['q']}%", q]
        sql += " ORDER BY s.date DESC, s.id DESC"
        total = to_int(self.db.scalar(
            "SELECT COUNT(*) FROM (" + sql + ")", params, 0))
        limit = to_int(p.get("limit"), 30)
        offset = to_int(p.get("offset"))
        rows = self.db.query(sql + " LIMIT ? OFFSET ?", params + [limit, offset])
        for r in rows:
            r["status_label"] = sales.PAYMENT_STATUS.get(r["payment"], r["status"]) if not r["voided"] else "DIBATALKAN"
            r["time"] = parse_dt(r["date"]).strftime("%H:%M")
        summary = self.db.one(
            "SELECT COUNT(*) n, COALESCE(SUM(total),0) total, COALESCE(SUM(omzet),0) omzet "
            "FROM (" + sql + ")", params) or {}
        return {"sales": rows, "total": total, "summary": summary, "limit": limit, "offset": offset}

    def sale_get(self, p, user):
        sale = self.db.one("SELECT * FROM sales WHERE id=?", (to_int(p.get("id")),))
        if not sale:
            raise ApiError("Transaksi tidak ditemukan", 404)
        sale["items"] = sales.get_sale_items(self.db, sale["id"])
        sale["status_label"] = sales.PAYMENT_STATUS.get(sale["payment"], sale["status"]) if not sale["voided"] else "DIBATALKAN"
        jr = self.db.query(
            "SELECT jl.account_code, a.name, jl.debit, jl.credit FROM journal_lines jl "
            "JOIN accounts a ON a.code=jl.account_code WHERE jl.journal_id=?", (sale["journal_id"],))
        sale["journal"] = jr
        rec = self.db.one("SELECT * FROM receivables WHERE sale_id=?", (sale["id"],))
        sale["receivable"] = rec
        return {"sale": sale}

    def sale_void(self, p, user):
        try:
            return sales.void_sale(self.db, to_int(p.get("id")), p.get("reason") or "Pembatalan", user)
        except sales.SaleError as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def sale_receipt(self, p, user):
        sale_id = to_int(p.get("id"))
        sale = self.db.one("SELECT * FROM sales WHERE id=?", (sale_id,))
        if not sale:
            raise ApiError("Transaksi tidak ditemukan", 404)
        path = PREVIEW_DIR / f"struk-{sale_id}.png"
        info = preview_png(self.db, self.settings(), sale_id, str(path))
        return {"ok": True, "url": file_url(path), "text": info["text"], "kind": info["kind"],
                "sale": info["sale"]}

    def sale_print(self, p, user):
        try:
            res = print_sale(self.db, self.settings(), to_int(p.get("id")), user,
                             to_int(p.get("copies"), 1))
            return res
        except Exception as exc:
            raise ApiError(f"Gagal mencetak: {exc}")

    def receipt_test(self, p, user):
        from .receipt import test_print
        try:
            return test_print(self.settings(), p.get("printer") or "")
        except Exception as exc:
            raise ApiError(f"Gagal mencetak: {exc}")

    def printers(self, p, user):
        return {"printers": list_printers()}

    def print_jobs(self, p, user):
        return {"jobs": self.db.query("SELECT * FROM printer_jobs ORDER BY id DESC LIMIT 50")}

    # ==================================================================
    # Shift kasir
    # ==================================================================
    def shift_open(self, p, user):
        open_shift = self.db.one("SELECT * FROM shifts WHERE status='OPEN' ORDER BY id DESC LIMIT 1")
        if open_shift:
            return {"ok": True, "shift": open_shift, "already": True}
        cur = self.db.execute(
            "INSERT INTO shifts(opened_at,user_id,user_name,opening_cash,status) VALUES(?,?,?,?,'OPEN')",
            (now_str(), (user or {}).get("id"), (user or {}).get("name"), to_int(p.get("opening_cash"))))
        self.db.commit()
        return {"ok": True, "shift": self.db.one("SELECT * FROM shifts WHERE id=?", (cur.lastrowid,))}

    def shift_close(self, p, user):
        shift = self.db.one("SELECT * FROM shifts WHERE status='OPEN' ORDER BY id DESC LIMIT 1")
        if not shift:
            raise ApiError("Tidak ada shift yang sedang buka")
        sales_rows = self.db.query(
            "SELECT payment, COUNT(*) n, SUM(total) total FROM sales WHERE shift_id=? AND voided=0 GROUP BY payment",
            (shift["id"],))
        tunai = sum(to_int(r["total"]) for r in sales_rows if r["payment"] == "tunai")
        count = sum(to_int(r["n"]) for r in sales_rows)
        total_sales = sum(to_int(r["total"]) for r in sales_rows)
        system_cash = to_int(shift["opening_cash"]) + tunai
        counted = to_int(p.get("counted_cash"), system_cash)
        self.db.execute(
            "UPDATE shifts SET closed_at=?,system_cash=?,counted_cash=?,difference=?,sale_count=?,"
            "sale_total=?,status='CLOSED',note=? WHERE id=?",
            (now_str(), system_cash, counted, counted - system_cash, count, total_sales,
             p.get("note"), shift["id"]))
        self.db.commit()
        return {"ok": True, "shift": self.db.one("SELECT * FROM shifts WHERE id=?", (shift["id"],)),
                "report": {"tunai": tunai, "count": count, "total": total_sales,
                           "system_cash": system_cash, "counted": counted,
                           "difference": counted - system_cash}}

    def shift_current(self, p, user):
        shift = self.db.one("SELECT * FROM shifts WHERE status='OPEN' ORDER BY id DESC LIMIT 1")
        history = self.db.query("SELECT * FROM shifts ORDER BY id DESC LIMIT 20")
        return {"shift": shift, "history": history}

    # ==================================================================
    # Piutang
    # ==================================================================
    def receivables(self, p, user):
        sql = ("SELECT r.*, c.name AS customer_name, c.type AS customer_type, s.number AS sale_number, "
               "s.date AS sale_date, (r.amount-r.paid_total) AS remaining "
               "FROM receivables r JOIN customers c ON c.id=r.customer_id "
               "LEFT JOIN sales s ON s.id=r.sale_id WHERE 1=1")
        params = []
        if p.get("status"):
            sql += " AND r.status IN (" + ",".join("?" * len(str(p['status']).split(','))) + ")"
            params += [x.strip().upper() for x in str(p["status"]).split(",")]
        if p.get("customer_id"):
            sql += " AND r.customer_id=?"
            params.append(to_int(p["customer_id"]))
        if p.get("q"):
            sql += " AND (c.name LIKE ? OR s.number LIKE ?)"
            params += [f"%{p['q']}%", f"%{p['q']}%"]
        sql += " ORDER BY r.status, r.due_date, r.id DESC"
        rows = self.db.query(sql, params)
        summary = {
            "total": sum(to_int(r["amount"]) for r in rows),
            "paid": sum(to_int(r["paid_total"]) for r in rows),
            "remaining": sum(to_int(r["remaining"]) for r in rows),
            "count": len(rows),
            "overdue": sum(1 for r in rows if r["status"] != "LUNAS" and r["due_date"] and r["due_date"] < today_str()),
        }
        by_customer = self.db.query(
            "SELECT c.id, c.name, c.type, COALESCE(SUM(r.amount-r.paid_total),0) remaining, COUNT(*) n "
            "FROM receivables r JOIN customers c ON c.id=r.customer_id "
            "WHERE r.status IN ('BELUM_LUNAS','SEBAGIAN') GROUP BY c.id ORDER BY remaining DESC")
        return {"receivables": rows, "summary": summary, "by_customer": by_customer}

    def receivable_pay(self, p, user):
        try:
            res = sales.pay_receivable(self.db, self.settings(), to_int(p.get("id")),
                                       to_int(p.get("amount")), p.get("method") or "tunai",
                                       p.get("date"), p.get("note") or "", user)
            return res
        except sales.SaleError as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def receivable_history(self, p, user):
        rows = self.db.query(
            "SELECT rp.*, c.name AS customer_name FROM receivable_payments rp "
            "JOIN receivables r ON r.id=rp.receivable_id JOIN customers c ON c.id=r.customer_id "
            "ORDER BY rp.id DESC LIMIT 100")
        return {"payments": rows}

    # ==================================================================
    # Invoice
    # ==================================================================
    def invoices(self, p, user):
        rows = inv_mod.invoice_rows(self.db)
        if p.get("status"):
            rows = [r for r in rows if r["status"] == p["status"]]
        return {"invoices": rows, "summary": {
            "total": sum(to_int(r["total"]) for r in rows),
            "paid": sum(to_int(r["paid_total"]) for r in rows),
            "balance": sum(to_int(r["balance"]) for r in rows),
        }}

    def invoice_get(self, p, user):
        inv = inv_mod.get_invoice(self.db, to_int(p.get("id")))
        if not inv:
            raise ApiError("Invoice tidak ditemukan", 404)
        return {"invoice": inv}

    def invoice_save(self, p, user):
        try:
            inv = inv_mod.save_invoice(self.db, p.get("invoice") or p, user)
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))
        self._log(user, "invoice_save", inv["number"])
        return {"ok": True, "invoice": inv}

    def invoice_delete(self, p, user):
        iid = to_int(p.get("id"))
        inv = self.db.one("SELECT * FROM invoices WHERE id=?", (iid,))
        if not inv:
            raise ApiError("Invoice tidak ditemukan", 404)
        if to_int(inv["paid_total"]) > 0:
            raise ApiError("Invoice dengan pembayaran tidak dapat dihapus")
        self.db.execute("DELETE FROM invoice_items WHERE invoice_id=?", (iid,))
        self.db.execute("DELETE FROM invoices WHERE id=?", (iid,))
        self.db.commit()
        return {"ok": True}

    def invoice_build(self, p, user):
        customer_id = to_int(p.get("customer_id"))
        start = p.get("period") or now_str()[:7]
        y, m = map(int, start.split("-"))
        date = p.get("date") or f"{y}-{m:02d}-01"
        due = p.get("due_date") or f"{y}-{m:02d}-25"
        data = inv_mod.build_invoice_from_receivables(self.db, customer_id, date, due)
        customer = self.db.one("SELECT * FROM customers WHERE id=?", (customer_id,))
        data["customer"] = customer
        data["total"] = sum(to_int(i["price"]) for i in data["items"])
        data["number"] = inv_mod.next_invoice_number(self.db, date)
        return data

    def invoice_pdf(self, p, user):
        inv = inv_mod.get_invoice(self.db, to_int(p.get("id")))
        if not inv:
            raise ApiError("Invoice tidak ditemukan", 404)
        # simpan kustomisasi pre-print
        payload = p.get("invoice")
        if payload:
            inv = inv_mod.save_invoice(self.db, {**payload, "id": inv["id"]}, user)
        path = export_path(f"Invoice-{inv['number'].replace('/', '-')}.pdf")
        pdf_invoice.pdf_invoice(self.db, self.settings(), str(path), inv)
        return {"ok": True, "url": file_url(path), "file": str(path), "name": path.name}

    def invoice_print(self, p, user):
        path = export_path(f"Invoice-{to_int(p.get('id'))}.pdf")
        inv = inv_mod.get_invoice(self.db, to_int(p.get("id")))
        if not inv:
            raise ApiError("Invoice tidak ditemukan", 404)
        pdf_invoice.pdf_invoice(self.db, self.settings(), str(path), inv)
        opened = self.open_file({"path": str(path)}, user)
        return {"ok": True, "url": file_url(path), "open": opened}

    # ==================================================================
    # Kas & operasional
    # ==================================================================
    def expenses(self, p, user):
        rows = cash.expense_rows(self.db, p.get("date_from"), p.get("date_to"))
        return {"expenses": rows, "summary": {"total": sum(to_int(r["amount"]) for r in rows)},
                "accounts": self.db.query(
                    "SELECT * FROM accounts WHERE type='beban' AND code NOT LIKE '7-%' ORDER BY sort")}

    def expense_create(self, p, user):
        try:
            row = cash.create_expense(self.db, p.get("expense") or p, user)
            return {"ok": True, "expense": row}
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def expense_delete(self, p, user):
        try:
            return cash.delete_expense(self.db, to_int(p.get("id")))
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def restocks(self, p, user):
        rows = self.db.query("SELECT * FROM restocks ORDER BY id DESC LIMIT 100")
        for r in rows:
            r["items"] = self.db.query("SELECT * FROM restock_items WHERE restock_id=?", (r["id"],))
        return {"restocks": rows}

    def restock_create(self, p, user):
        try:
            row = cash.create_restock(self.db, p.get("restock") or p, user)
            return {"ok": True, "restock": row}
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def payables(self, p, user):
        rows = self.db.query("SELECT * FROM payables ORDER BY id DESC")
        return {"payables": rows, "total": sum(to_int(r["amount"]) - to_int(r["paid"]) for r in rows)}

    def payable_pay(self, p, user):
        try:
            return cash.pay_payable(self.db, to_int(p.get("id")), to_int(p.get("amount")),
                                    p.get("method") or "tunai", p.get("date"), p.get("note") or "", user)
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def deposits(self, p, user):
        rows = self.db.query("SELECT * FROM deposits ORDER BY id DESC LIMIT 100")
        total_in = to_int(self.db.scalar("SELECT SUM(amount) FROM deposits WHERE direction='IN'", (), 0))
        total_out = to_int(self.db.scalar("SELECT SUM(amount) FROM deposits WHERE direction='OUT'", (), 0))
        return {"deposits": rows, "total_in": total_in, "total_out": total_out,
                "balance": ledger.cash_balance(self.db, ledger.DEPOSIT_PPOB)}

    def deposit_create(self, p, user):
        try:
            return {"ok": True, "deposit": cash.create_deposit(self.db, p.get("deposit") or p, user)}
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def cash_accounts(self, p, user):
        accounts = ledger.cash_accounts(self.db)
        for a in accounts:
            a["balance"] = ledger.cash_balance(self.db, a["code"])
        return {"accounts": accounts, "total": sum(a["balance"] for a in accounts)}

    def stock_alerts(self, p, user):
        return {"items": self._low_stock()}

    def stock_moves(self, p, user):
        return {"moves": cash.stock_moves(self.db, to_int(p.get("product_id")) or None,
                                          p.get("date_from"), p.get("date_to"))}

    def stock_request(self, p, user):
        items = p.get("items") or []
        if not items:
            raise ApiError("Pilih minimal satu barang")
        for it in items:
            self.db.execute(
                "INSERT INTO stock_requests(created_at,product_id,product_name,qty,status,note,user_id) "
                "VALUES(?,?,?,?,?,?,?)",
                (now_str(), to_int(it.get("product_id")), it.get("name"), to_float(it.get("qty"), 1),
                 "PENGAJUAN", it.get("note"), (user or {}).get("id")))
        self.db.commit()
        return {"ok": True, "count": len(items)}

    def stock_requests(self, p, user):
        rows = self.db.query("SELECT * FROM stock_requests ORDER BY id DESC LIMIT 100")
        for r in rows:
            if r["status"] == "PENGAJUAN" and p.get("resolve_id") == r["id"]:
                pass
        return {"requests": rows}

    # ==================================================================
    # Karyawan & slip gaji
    # ==================================================================
    def employees(self, p, user):
        return {"employees": self.db.query("SELECT * FROM employees ORDER BY name")}

    def employee_save(self, p, user):
        payload = p.get("employee") or p
        if payload.get("id"):
            row = payroll_mod.update_employee(self.db, to_int(payload["id"]), payload)
        else:
            row = payroll_mod.create_employee(self.db, payload)
        self.db.commit()
        return {"ok": True, "employee": row}

    def payrolls(self, p, user):
        rows = payroll_mod.payroll_rows(self.db, p.get("period"))
        return {"payrolls": rows, "employees": self.db.query("SELECT * FROM employees WHERE active=1 ORDER BY name")}

    def payroll_create(self, p, user):
        try:
            row = payroll_mod.create_payroll(self.db, p.get("payroll") or p, user)
            return {"ok": True, "payroll": row}
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def payroll_pay(self, p, user):
        try:
            row = payroll_mod.pay_payroll(self.db, to_int(p.get("id")), p.get("method") or "tunai",
                                          p.get("date"), user)
            return {"ok": True, "payroll": row}
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def payroll_pdf(self, p, user):
        row = payroll_mod.get_payroll(self.db, to_int(p.get("id")))
        if not row:
            raise ApiError("Slip gaji tidak ditemukan", 404)
        path = export_path(f"Slip-Gaji-{row['number'].replace('/', '-')}.pdf")
        pdf_reports.pdf_slip_gaji(self.db, self.settings(), str(path), row)
        return {"ok": True, "url": file_url(path), "file": str(path), "name": path.name}

    # ==================================================================
    # Laporan & akuntansi
    # ==================================================================
    def _period(self, p):
        date_from = p.get("date_from") or month_bounds(now().year, now().month)[0]
        date_to = p.get("date_to") or now_str()[:10]
        return date_from, date_to

    def report_journal(self, p, user):
        date_from, date_to = self._period(p)
        rows = self.db.query(
            "SELECT j.id, j.number, j.biz_date, j.description, j.source, j.ref, j.locked, "
            "SUM(jl.debit) AS total FROM journals j JOIN journal_lines jl ON jl.journal_id=j.id "
            "WHERE j.biz_date BETWEEN ? AND ? GROUP BY j.id ORDER BY j.biz_date DESC, j.id DESC LIMIT 300",
            (date_from, date_to))
        return {"journals": rows, "date_from": date_from, "date_to": date_to}

    def journal_get(self, p, user):
        jid = to_int(p.get("id"))
        j = self.db.one("SELECT * FROM journals WHERE id=?", (jid,))
        if not j:
            raise ApiError("Jurnal tidak ditemukan", 404)
        j["lines"] = self.db.query(
            "SELECT jl.*, a.name, a.type FROM journal_lines jl LEFT JOIN accounts a ON a.code=jl.account_code "
            "WHERE jl.journal_id=? ORDER BY jl.id", (jid,))
        return {"journal": j}

    def trial_balance(self, p, user):
        date_from, date_to = self._period(p)
        tb = ledger.trial_balance(self.db, date_from, date_to)
        tb["date_from"], tb["date_to"] = date_from, date_to
        return tb

    def ledger(self, p, user):
        date_from, date_to = self._period(p)
        code = p.get("account_code") or ledger.KAS_TUNAI
        return ledger.ledger_entries(self.db, code, date_from, date_to)

    def income_statement(self, p, user):
        date_from, date_to = self._period(p)
        inc = ledger.income_statement(self.db, date_from, date_to)
        return inc

    def balance_sheet(self, p, user):
        date_to = p.get("date_to") or now_str()[:10]
        return ledger.balance_sheet(self.db, date_to)

    def equity_statement(self, p, user):
        date_from, date_to = self._period(p)
        return ledger.equity_statement(self.db, date_from, date_to)

    def cash_flow(self, p, user):
        date_from, date_to = self._period(p)
        return ledger.cash_flow(self.db, date_from, date_to)

    def report_export(self, p, user):
        kind = p.get("kind") or "jurnal"
        fmt = (p.get("format") or "pdf").lower()
        date_from, date_to = self._period(p)
        settings = self.settings()
        y = to_int(p.get("year"), now().year)
        names = {"jurnal": "Jurnal-Umum", "neraca_saldo": "Neraca-Saldo", "laba_rugi": "Laba-Rugi",
                 "neraca": "Neraca", "arus_kas": "Arus-Kas", "buku_besar": "Buku-Besar",
                 "ekuitas": "Perubahan-Ekuitas", "pajak": "Pajak-Bagi-Hasil",
                 "rekap_penjualan": "Rekap-Penjualan", "slip_gaji": "Slip-Gaji"}
        base = names.get(kind, kind)
        if fmt == "xlsx":
            path = export_path(f"{base}-{date_from}-{date_to}.xlsx")
            if kind == "jurnal":
                excel_export.xlsx_jurnal(self.db, settings, str(path), date_from, date_to)
            elif kind == "neraca_saldo":
                excel_export.xlsx_neraca_saldo(self.db, settings, str(path), date_from, date_to)
            elif kind == "laba_rugi":
                excel_export.xlsx_laba_rugi(self.db, settings, str(path), date_from, date_to)
            elif kind == "neraca":
                excel_export.xlsx_neraca(self.db, settings, str(path), date_to)
            elif kind == "arus_kas":
                excel_export.xlsx_arus_kas(self.db, settings, str(path), date_from, date_to)
            elif kind == "buku_besar":
                excel_export.xlsx_buku_besar(self.db, settings, str(path),
                                             p.get("account_code") or ledger.KAS_TUNAI, date_from, date_to)
            elif kind == "ekuitas":
                excel_export.xlsx_ekuitas(self.db, settings, str(path), date_from, date_to)
            elif kind == "pajak":
                excel_export.xlsx_pajak(self.db, settings, str(path), y)
            elif kind == "rekap_penjualan":
                path = export_path(f"Rekap-Penjualan-{date_from}.xlsx")
                self._rekap_xlsx(str(path), date_from, date_to)
            else:
                raise ApiError("Format Excel belum tersedia untuk laporan ini")
        else:
            path = export_path(f"{base}-{date_from}-{date_to}.pdf")
            if kind == "jurnal":
                pdf_reports.pdf_jurnal(self.db, settings, str(path), date_from, date_to)
            elif kind == "neraca_saldo":
                pdf_reports.pdf_neraca_saldo(self.db, settings, str(path), date_from, date_to)
            elif kind == "laba_rugi":
                pdf_reports.pdf_laba_rugi(self.db, settings, str(path), date_from, date_to)
            elif kind == "neraca":
                pdf_reports.pdf_neraca(self.db, settings, str(path), date_to)
            elif kind == "arus_kas":
                pdf_reports.pdf_arus_kas(self.db, settings, str(path), date_from, date_to)
            elif kind == "buku_besar":
                pdf_reports.pdf_buku_besar(self.db, settings, str(path),
                                           p.get("account_code") or ledger.KAS_TUNAI, date_from, date_to)
            elif kind == "ekuitas":
                pdf_reports.pdf_ekuitas(self.db, settings, str(path), date_from, date_to)
            elif kind == "pajak":
                pdf_reports.pdf_pajak(self.db, settings, str(path), y)
            elif kind == "rekap_penjualan":
                pdf_reports.pdf_rekap_penjualan(self.db, settings, str(path), date_from, date_to)
            else:
                raise ApiError("Laporan tidak dikenal")
        self._log(user, "report_export", f"{kind} {fmt} {path.name}")
        opened = self.open_file({"path": str(path)}, user) if p.get("open") else None
        return {"ok": True, "url": file_url(path), "file": str(path), "name": path.name, "open": opened}

    def _rekap_xlsx(self, path, date_from, date_to):
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
        rows = self.db.query(
            "SELECT u.name AS unit_name, COUNT(si.id) n, SUM(si.subtotal) omzet, SUM(si.hpp*si.qty) hpp "
            "FROM sale_items si JOIN sales s ON s.id=si.sale_id LEFT JOIN units u ON u.id=si.unit_id "
            "WHERE s.biz_date BETWEEN ? AND ? AND s.voided=0 GROUP BY si.unit_id", (date_from, date_to))
        wb = Workbook()
        ws = wb.active
        ws.title = "Rekap Penjualan"
        ws.append(["Rekapitulasi Penjualan per Unit Usaha"])
        ws["A1"].font = Font(bold=True, size=13)
        ws.append([f"Periode {date_from} s/d {date_to}"])
        ws.append([])
        ws.append(["Unit Usaha", "Jumlah Transaksi", "Omzet", "HPP", "Margin", "% Kontribusi"])
        for c in ws[4]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="0F766E")
        start = 5
        for r in rows:
            ws.append([r["unit_name"], r["n"], r["omzet"], r["hpp"], None, None])
        end = ws.max_row
        for i in range(start, end + 1):
            ws.cell(row=i, column=5, value=f"=C{i}-D{i}")
            ws.cell(row=i, column=6, value=f"=IF(SUM($C${start}:$C${end})=0,0,C{i}/SUM($C${start}:$C${end}))")
            ws.cell(row=i, column=6).number_format = "0.0%"
            for col in (3, 4, 5):
                ws.cell(row=i, column=col).number_format = '#,##0'
        ws.append(["TOTAL", f"=SUM(B{start}:B{end})", f"=SUM(C{start}:C{end})", f"=SUM(D{start}:D{end})",
                   f"=SUM(E{start}:E{end})", f"=SUM(F{start}:F{end})"])
        for col in range(1, 7):
            ws.cell(row=ws.max_row, column=col).font = Font(bold=True)
        from openpyxl.utils import get_column_letter as _gcl
        for i, w in enumerate([32, 18, 16, 16, 16, 14], start=1):
            ws.column_dimensions[_gcl(i)].width = w
        wb.save(path)
        return path

    # ==================================================================
    # Pajak & tutup buku
    # ==================================================================
    def closings(self, p, user):
        rows = closing.closings(self.db)
        taxes = self.db.query("SELECT * FROM taxes ORDER BY year DESC")
        for t in taxes:
            t["period_label"] = f"Tahun {t['year']}"
        return {"closings": rows, "taxes": taxes,
                "current_period": f"{now().year:04d}-{now().month:02d}"}

    def month_summary(self, p, user):
        y, m = (p.get("period") or f"{now().year}-{now().month:02d}").split("-")
        return closing.month_summary(self.db, int(y), int(m))

    def close_month(self, p, user):
        period = p.get("period") or f"{now().year}-{now().month:02d}"
        y, m = period.split("-")
        try:
            summary = closing.close_month(self.db, int(y), int(m), user)
            self._log(user, "close_month", period)
            return {"ok": True, "summary": summary}
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def year_summary(self, p, user):
        y = to_int(p.get("year"), now().year)
        summary = closing.year_summary(self.db, y)
        tax = closing.get_tax(self.db, y)
        settings = self.settings()
        preview = {
            "omzet": summary["omzet"], "omzet_kas": summary["omzet_kas"],
            "laba_bersih": summary["laba_bersih"],
            "pph_rate": float(settings.get("pph_rate", 0.5)),
            "pph": int(round(summary["omzet"] * float(settings.get("pph_rate", 0.5)) / 100)),
            "pades_mode": settings.get("pades_mode"),
        }
        base = summary["omzet"] if settings.get("pades_mode") != "kas" else summary["omzet_kas"]
        preview["pades"] = (to_int(settings.get("pades_nominal")) if settings.get("pades_mode") == "nominal"
                            else int(round(base * float(settings.get("pades_rate", 10)) / 100)))
        preview["kas_bumdes"] = int(round(summary["omzet"] * float(settings.get("kas_bumdes_rate", 8)) / 100))
        return {"summary": summary, "tax": tax, "preview": preview}

    def close_year(self, p, user):
        y = to_int(p.get("year"), now().year)
        try:
            tax = closing.close_year(self.db, y, self.settings(), user)
            self._log(user, "close_year", y)
            return {"ok": True, "tax": tax}
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def tax_detail(self, p, user):
        y = to_int(p.get("year"), now().year)
        tax = closing.get_tax(self.db, y)
        return {"tax": tax, "outstanding": closing.tax_outstanding(self.db, y),
                "payments": closing.tax_payments(self.db, tax["id"]) if tax else []}

    def tax_pay(self, p, user):
        try:
            return closing.pay_tax(self.db, to_int(p.get("year")), p.get("kind") or "pph",
                                   to_int(p.get("amount")), p.get("method") or "tunai",
                                   p.get("date"), p.get("note") or "", user)
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    def run_auto_close(self, p, user):
        try:
            return {"ok": True, "results": closing.run_auto_close(self.db, self.settings(), user)}
        except Exception as exc:
            self.db.rollback()
            raise ApiError(str(exc))

    # ==================================================================
    # Akun & password
    # ==================================================================
    def change_password(self, p, user):
        if not user:
            raise ApiError("Belum login", 401)
        old = p.get("old_password") or ""
        new = p.get("new_password") or ""
        row = self.db.one("SELECT * FROM users WHERE id=?", (user["id"],))
        if not verify_password(old, row["password_hash"]):
            raise ApiError("Password lama salah")
        if len(new) < 6:
            raise ApiError("Password baru minimal 6 karakter")
        self.db.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(new), user["id"]))
        self.db.commit()
        return {"ok": True}

    def users(self, p, user):
        return {"users": [self._public_user(r) for r in self.db.query("SELECT * FROM users ORDER BY id")]}

    def user_save(self, p, user):
        payload = p.get("user") or p
        username = (payload.get("username") or "").strip().lower()
        name = (payload.get("name") or "").strip()
        if not username or not name:
            raise ApiError("Username dan nama wajib diisi")
        if payload.get("id"):
            uid = to_int(payload["id"])
            self.db.execute("UPDATE users SET username=?,name=?,role=?,is_active=? WHERE id=?",
                            (username, name, payload.get("role") or "admin",
                             1 if payload.get("is_active", 1) else 0, uid))
            if payload.get("password"):
                self.db.execute("UPDATE users SET password_hash=? WHERE id=?",
                                (hash_password(payload["password"]), uid))
        else:
            if self.db.one("SELECT id FROM users WHERE lower(username)=?", (username,)):
                raise ApiError("Username sudah digunakan")
            if not payload.get("password"):
                raise ApiError("Password wajib diisi")
            self.db.execute(
                "INSERT INTO users(username,name,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                (username, name, hash_password(payload["password"]), payload.get("role") or "admin", now_str()))
            uid = self.db.one("SELECT id FROM users WHERE lower(username)=?", (username,))["id"]
        self.db.commit()
        row = self.db.one("SELECT * FROM users WHERE id=?", (uid,))
        return {"ok": True, "user": self._public_user(row)}

    def user_delete(self, p, user):
        uid = to_int(p.get("id"))
        if uid == (user or {}).get("id"):
            raise ApiError("Tidak dapat menghapus akun yang sedang digunakan")
        if to_int(self.db.scalar("SELECT COUNT(*) FROM users", (), 0)) <= 1:
            raise ApiError("Minimal satu akun harus ada")
        self.db.execute("DELETE FROM users WHERE id=?", (uid,))
        self.db.commit()
        return {"ok": True}

    def audit_log(self, p, user):
        return {"logs": self.db.query("SELECT * FROM audit_log ORDER BY id DESC LIMIT 200")}

    # ==================================================================
    # File helper
    # ==================================================================
    def open_file(self, p, user):
        path = p.get("path")
        if not path:
            raise ApiError("Path kosong")
        resolved = Path(path).resolve()
        allowed_roots = [DATA_DIR.resolve(), BACKUP_DIR.resolve(), EXPORT_DIR.resolve()]
        if not any(str(resolved).startswith(str(root)) for root in allowed_roots):
            raise ApiError("Akses file ditolak", 403)
        if not resolved.exists():
            raise ApiError("File tidak ditemukan", 404)
        result = {"ok": True, "path": str(resolved)}
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(resolved))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(resolved)])
            else:
                subprocess.Popen(["xdg-open", str(resolved)])
            result["opened"] = True
        except Exception:
            result["opened"] = False
        return result

    def list_exports(self, p, user):
        files = []
        for f in sorted(EXPORT_DIR.glob("*"), key=lambda x: x.stat().st_mtime, reverse=True)[:50]:
            files.append({"name": f.name, "url": file_url(f), "size": f.stat().st_size,
                          "time": datetime.fromtimestamp(f.stat().st_mtime).strftime("%d/%m/%Y %H:%M")})
        return {"files": files}

    def income_by_unit(self, p, user):
        date_from, date_to = self._period(p)
        rows = self.db.query(
            "SELECT u.id, u.name, u.code, u.color, COALESCE(SUM(si.revenue),0) revenue, "
            "COALESCE(SUM(si.hpp*si.qty),0) cost, COUNT(DISTINCT s.id) trx "
            "FROM units u LEFT JOIN sale_items si ON si.unit_id=u.id "
            "LEFT JOIN sales s ON s.id=si.sale_id AND s.biz_date BETWEEN ? AND ? AND s.voided=0 "
            "WHERE s.id IS NOT NULL GROUP BY u.id ORDER BY revenue DESC", (date_from, date_to))
        return {"rows": rows, "date_from": date_from, "date_to": date_to}

    def health(self, p, user):
        return {"ok": True, "time": now_str(), "db": self.db.path,
                "app_dir": str(DATA_DIR), "version": "1.0.0"}

    def demo_reset(self, p, user):
        """Reset database demo (hapus semua data & buat ulang contoh). Guard: wajib ketik RESET."""
        if (p.get("confirm") or "").upper() != "RESET":
            raise ApiError("Ketik RESET untuk konfirmasi")
        try:
            self._db.conn.close()
        except Exception:
            pass
        from .config import DB_PATH
        from .db import Database, set_db
        for suffix in ("", "-wal", "-shm"):
            try:
                Path(str(DB_PATH) + suffix).unlink(missing_ok=True)
            except OSError:
                pass
        from .bootstrap import init_database
        new_db = Database(DB_PATH)
        init_database(new_db, with_demo=True)
        set_db(new_db)
        self._db = new_db
        return {"ok": True, "message": "Database demo dibuat ulang. Silakan login ulang."}
