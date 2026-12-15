"""Inisialisasi database saat aplikasi dijalankan."""
from __future__ import annotations

import json
import shutil
from datetime import datetime

from .config import BACKUP_DIR, get_settings
from .demo import seed_demo
from .schema import create_schema, seed_master
from .timeutil import now_str


def init_database(db, with_demo: bool | None = None) -> dict:
    """Buat skema, seed master, dan (opsional) data demo sekali saja."""
    fresh = not db.one("SELECT name FROM sqlite_master WHERE type='table' AND name='sales'")
    create_schema(db)
    try:
        from .schema import create_extra_indexes
        create_extra_indexes(db)
    except Exception as exc:
        print("[bootstrap] indeks tambahan:", exc)
    seed_master(db)
    settings = get_settings(db)
    demo_created = False
    if with_demo is None:
        with_demo = bool(settings.get("seed_demo", 1))
    if with_demo and fresh:
        try:
            demo_created = seed_demo(db, settings)
        except Exception as exc:  # jangan sampai aplikasi gagal jalan
            print("[bootstrap] seed demo gagal:", exc)
    db.execute(
        "INSERT INTO app_state(key,value) VALUES('installed_at',?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (now_str(),)
    )
    db.commit()
    return {"fresh": fresh, "demo": demo_created}


def backup_daily(db):
    """Salin DB ke folder backup sekali per hari (maks 30 file)."""
    today = now_str()[:10]
    target = BACKUP_DIR / f"bumdes-{today}.db"
    if target.exists():
        return None
    try:
        db.checkpoint()
        # verifikasi hasil salinan sebelum dianggap sukses
        shutil.copy2(db.path, target)
        probe = __import__("sqlite3").connect(str(target))
        try:
            if probe.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                target.unlink(missing_ok=True)
                return None
        finally:
            probe.close()
        files = sorted(BACKUP_DIR.glob("bumdes-*.db"))
        for old in files[:-30]:
            old.unlink(missing_ok=True)
        return str(target)
    except Exception as exc:
        print("[backup] gagal:", exc)
        return None


def verify_copy(path) -> bool:
    """Pastikan berkas salinan SQLite dapat dibuka dan sehat."""
    import sqlite3 as _sq
    try:
        probe = _sq.connect(str(path))
        try:
            return probe.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        finally:
            probe.close()
    except Exception:
        return False
