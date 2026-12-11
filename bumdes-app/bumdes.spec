# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec — membangun BUMDes Banyu Bening.exe (Windows, 100% offline).

Cara pakai (di Windows, setelah `pip install -r requirements.txt pyinstaller`):

    python -m PyInstaller bumdes.spec --noconfirm --clean

Hasil: dist\\BUMDes Banyu Bening\\BUMDes Banyu Bening.exe
Folder `data/` (database, upload, backup) otomatis dibuat di samping .exe.
"""
from pathlib import Path
import sys

ROOT = Path(SPECPATH).resolve()
APP_NAME = "BUMDes Banyu Bening"

# Aplikasi tidak lagi membawa logo bawaan — logo diunggah pengguna dan
# tersimpan di folder data/uploads/ di samping .exe.
datas = [
    (str(ROOT / "web"), "web"),
]
# PyWebView butuh ikon & runtime WebView2 bila tersedia
hiddenimports = [
    "webview", "webview.platforms.edgechromium", "webview.platforms.winforms",
    "reportlab.pdfbase.ttfonts", "reportlab.graphics.barcode",
    "openpyxl.cell._writer", "PIL._tkinter_finder", "tzdata", "qrcode",
]
try:
    import webview  # noqa: F401
    hiddenimports += ["clr_loader", "pythonnet"]
except Exception:
    pass

a = Analysis(
    [str(ROOT / "bumdes" / "app.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "scipy", "pandas", "IPython", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,          # tanpa jendela konsol hitam
    # Ikon .exe opsional: taruh logo.ico di folder ini bila ingin ikon kustom.
    icon=str(ROOT / "logo.ico") if (ROOT / "logo.ico").exists() else None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name=APP_NAME,
)
