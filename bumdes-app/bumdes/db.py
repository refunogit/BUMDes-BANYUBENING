"""Database layer update: commit manual & transaksi."""
from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

from .config import DB_PATH


class Database:
    def __init__(self, path: Path | str | None = None):
        self.path = str(path or DB_PATH)
        self._lock = threading.RLock()          # serialisasi akses lintas-thread
        self._tx_depth = 0                      # kedalaman transaksi bertingkat
        # isolation_level=None → autocommit; transaksi dikelola manual oleh
        # db.tx() memakai BEGIN IMMEDIATE agar atomik dan tahan konkurensi.
        self.conn = sqlite3.connect(self.path, check_same_thread=False, timeout=30,
                                     isolation_level=None)
        self.conn.row_factory = sqlite3.Row
        # WAL: pembaca tidak memblokir penulis. busy_timeout: tunggu, jangan gagal.
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.execute("PRAGMA busy_timeout=15000")
        self.conn.execute("PRAGMA wal_autocheckpoint=400")
        # deteksi korupsi sejak awal agar aplikasi tidak diam-diam merusak data
        try:
            state = self.conn.execute("PRAGMA quick_check").fetchone()[0]
            if state not in ("ok", None):
                raise RuntimeError(f"Database terindikasi rusak: {state}. "
                                   f"Pulihkan dari folder data/backup/.")
        except sqlite3.DatabaseError as exc:
            raise RuntimeError(f"Database tidak dapat dibuka: {exc}") from exc

    # -- query helpers -------------------------------------------------
    def execute(self, sql: str, params: tuple | list = ()) -> sqlite3.Cursor:
        """Jalankan statement (belum commit). Gunakan db.commit() / db.tx()."""
        return self.conn.execute(sql, params)

    def executemany(self, sql: str, seq) -> sqlite3.Cursor:
        return self.conn.executemany(sql, seq)

    def query(self, sql: str, params: tuple | list = ()) -> list[dict]:
        cur = self.conn.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]

    def one(self, sql: str, params: tuple | list = ()) -> dict | None:
        cur = self.conn.execute(sql, params)
        row = cur.fetchone()
        return dict(row) if row else None

    def scalar(self, sql: str, params: tuple | list = (), default=None):
        cur = self.conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            return default
        value = row[0]
        return default if value is None else value

    def commit(self):
        self.conn.commit()

    def checkpoint(self):
        """Gabungkan WAL ke berkas utama agar backup/salin-DB aman."""
        try:
            self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            return True
        except Exception:
            return False

    def health(self) -> dict:
        """Ringkasan kesehatan DB (dipakai dasbor & pengaturan)."""
        try:
            q = self.conn.execute("PRAGMA quick_check").fetchone()[0]
            mode = self.conn.execute("PRAGMA journal_mode").fetchone()[0]
            fk = len(self.conn.execute("PRAGMA foreign_key_check").fetchall())
            size = Path(self.path).stat().st_size if Path(self.path).exists() else 0
            return {"ok": q == "ok" and fk == 0, "quick_check": q, "journal_mode": mode,
                    "fk_violations": fk, "size_kb": round(size / 1024, 1)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def rollback(self):
        self.conn.rollback()

    @contextmanager
    def tx(self):
        """Konteks transaksi atomik.

        Memakai BEGIN IMMEDIATE: kunci tulis diambil sejak awal sehingga dua
        permintaan yang berjalan bersamaan tidak dapat saling menimpa
        (mencegah stok minus, nomor dokumen ganda, dan jurnal pajak ganda).
        Transaksi bertingkat memakai SAVEPOINT.
        """
        with self._lock:
            outer = self._tx_depth == 0
            if outer:
                self.conn.execute("BEGIN IMMEDIATE")
            else:
                self.conn.execute(f"SAVEPOINT sp_{self._tx_depth}")
            self._tx_depth += 1
            try:
                yield self
                self._tx_depth -= 1
                if outer:
                    self.conn.commit()
                else:
                    self.conn.execute(f"RELEASE sp_{self._tx_depth}")
            except BaseException:
                self._tx_depth -= 1
                try:
                    if outer:
                        self.conn.rollback()
                    else:
                        self.conn.execute(f"ROLLBACK TO sp_{self._tx_depth}")
                        self.conn.execute(f"RELEASE sp_{self._tx_depth}")
                except sqlite3.Error:
                    pass
                raise

    def table_columns(self, table: str) -> list[str]:
        return [r["name"] for r in self.query(f"PRAGMA table_info({table})")]

    def ensure_column(self, table: str, column: str, sql_type: str):
        if column not in self.table_columns(table):
            self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type}")

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass


_db: Database | None = None


def get_db() -> Database:
    global _db
    if _db is None:
        _db = Database()
    return _db


def set_db(db: Database | None):
    global _db
    _db = db
