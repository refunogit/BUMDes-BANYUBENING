"""Konfigurasi aplikasi, lokasi data, dan pengaturan bawaan."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

APP_NAME = "BUMDes Banyu Bening"
APP_VERSION = "1.0.0"


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):  # PyInstaller
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


BASE_DIR = _base_dir()
DATA_DIR = Path(os.environ.get("BUMDES_DATA_DIR", BASE_DIR / "data"))
WEB_DIR = Path(os.environ.get("BUMDES_WEB_DIR", BASE_DIR / "web"))
ASSETS_DIR = BASE_DIR / "assets"
UPLOAD_DIR = DATA_DIR / "uploads"
BACKUP_DIR = DATA_DIR / "backup"
DB_PATH = DATA_DIR / "bumdes.db"

for folder in (DATA_DIR, UPLOAD_DIR, BACKUP_DIR):
    folder.mkdir(parents=True, exist_ok=True)

TIMEZONE = "Asia/Jakarta"


DEFAULT_SETTINGS: dict = {
    # Profil BUMDes
    "nama_bumdes": "BUMDes Banyu Bening",
    "subjudul_bumdes": "Unit Usaha Terpadu - Desa Plipir",
    "badan_hukum": "Badan Usaha Milik Desa",
    "alamat_bumdes": "Jl. Raya Plipir No. 01, Desa Plipir",
    "desa": "Plipir",
    "kecamatan": "Purworejo",
    "kabupaten": "Purworejo",
    "provinsi": "Jawa Tengah",
    "kode_pos": "54173",
    "telp_bumdes": "0812-3456-7890",
    "email_bumdes": "bumdes.banyubening@gmail.com",
    "website_bumdes": "www.bumdesbanyubening.id",
    "nama_ketua": "H. Sutrisno",
    "jabatan_ketua": "Ketua BUMDes",
    "nama_bendahara": "Siti Aminah, S.E.",
    "jabatan_bendahara": "Bendahara",
    "nama_sekretaris": "Rina Wulandari",
    "jabatan_sekretaris": "Sekretaris",
    # Logo diunggah pengguna (tidak ada logo bawaan).
    #   logo_path     → kop laporan/invoice/slip & struk retail
    #   logo_pln_path → logo PLN pada struk pembayaran listrik
    "logo_path": "",
    "logo_pln_path": "",
    "invoice_logo_path": "",
    "stempel_path": "",
    # Jam operasional
    "jam_buka": "08:00",
    "jam_tutup": "15:00",
    "auto_close": 1,
    "zona_waktu": "WIB",
    # Printer thermal
    "printer_name": "",
    "printer_width": 32,
    "printer_auto": 0,
    "show_logo_struk": 1,
    "show_logo_pln_struk": 1,
    "footer_struk": "Terima kasih telah berbelanja.\nBarang yang sudah dibeli tidak dapat ditukar.",
    "footer_struk_pln": "Terima kasih. Simpan struk ini sebagai bukti pembayaran yang sah.",
    "kebijakan_retur": "Barang/ jasa yang sudah dibeli\ntidak dapat dikembalikan.",
    # QRIS GoPay
    "qris_enabled": 1,
    "qris_merchant": "GoPay Merchant BUMDes",
    "qris_nmid": "ID1029384756",
    "qris_path": "",
    # Tarif unit usaha
    "tarif_banner_m2": 35000,
    "tarif_banner_desain": 25000,
    "tarif_banner_mataayam": 2000,
    "tarif_fotocopy": 300,
    "admin_bank_listrik": 1900,
    "biaya_layanan_listrik": 2500,
    "margin_pulsa": 2000,
    # Pajak & bagi hasil
    "pph_rate": 0.5,
    "pades_mode": "persen",  # persen | nominal | kas
    "pades_rate": 10.0,
    "pades_nominal": 100000,
    "kas_bumdes_rate": 8.0,
    # Invoice & slip
    "invoice_terms": "1. Pembayaran paling lambat sesuai tanggal jatuh tempo.\n2. Pembayaran melalui transfer ke rekening BUMDes atau tunai ke kantor.\n3. Invoice ini sah tanpa tanda tangan basah.",
    "invoice_rekening": "Bank BRI Cab. Purworejo\nNo. Rek. 0123-01-045678-53-1\na.n. BUMDes Banyu Bening",
    "invoice_notes": "Mohon cantumkan nomor invoice pada berita transfer.",
    "slip_gaji_pokok": 500000,
    # Lain-lain
    "theme": "light",
    "seed_demo": 1,
    "nama_aplikasi": APP_NAME,
}


def get_settings(db) -> dict:
    """Gabungkan seluruh settings dari DB dengan defaults."""
    data = dict(DEFAULT_SETTINGS)
    try:
        for row in db.execute("SELECT key, value FROM settings"):
            raw = row["value"]
            try:
                data[row["key"]] = json.loads(raw)
            except (TypeError, ValueError):
                data[row["key"]] = raw
    except Exception:
        pass
    return data


def save_settings(db, patch: dict):
    for key, value in patch.items():
        if isinstance(value, bool):
            value = 1 if value else 0
        raw = json.dumps(value)
        db.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, raw),
        )
