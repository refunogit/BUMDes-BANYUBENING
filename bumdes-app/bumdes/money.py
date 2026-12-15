"""Helper uang, pembulatan, dan terbilang."""
from __future__ import annotations

import json
import math

SATUAN = ["", "Satu", "Dua", "Tiga", "Empat", "Lima", "Enam", "Tujuh", "Delapan", "Sembilan",
          "Sepuluh", "Sebelas"]


def to_int(value, default=0) -> int:
    """Konversi nilai dari JSON/form ke int rupiah."""
    if value is None or value == "":
        return default
    try:
        if isinstance(value, str):
            value = value.replace("Rp", "").replace(" ", "").replace(".", "").replace(",", ".")
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def to_float(value, default=0.0) -> float:
    if value is None or value == "":
        return default
    try:
        if isinstance(value, str):
            value = value.replace("Rp", "").replace(" ", "").replace(".", "").replace(",", ".")
        return float(value)
    except (TypeError, ValueError):
        return default


def fmt_rp(value, prefix="Rp ") -> str:
    try:
        value = int(round(float(value)))
    except (TypeError, ValueError):
        value = 0
    neg = value < 0
    s = f"{abs(value):,}".replace(",", ".")
    return f"{'-' if neg else ''}{prefix}{s}"


def round_up_500(total: int) -> int:
    """Pembulatan ke atas kelipatan Rp 500.

    Ekor 001-499 -> ke 500; ekor 501-999 -> ke 1.000; pas 000/500 tetap.
    Contoh: 30.023 -> 30.500 (selisih 477); 30.685 -> 31.000 (selisih 315).
    """
    total = int(round(total))
    base = (total // 500) * 500
    if total <= 0:
        return 0
    if total == base:
        return total
    return base + 500


def selisih_pembulatan(raw: int) -> tuple[int, int]:
    """Kembalikan (total_bulat, selisih)."""
    bulat = round_up_500(raw)
    return bulat, bulat - int(round(raw))


def _terbilang(n: int) -> str:
    n = abs(n)
    if n < 12:
        return SATUAN[n]
    if n < 20:
        return _terbilang(n - 10) + " Belas"
    if n < 100:
        return _terbilang(n // 10) + " Puluh " + _terbilang(n % 10)
    if n < 200:
        return "Seratus " + _terbilang(n - 100)
    if n < 1000:
        return _terbilang(n // 100) + " Ratus " + _terbilang(n % 100)
    if n < 2000:
        return "Seribu " + _terbilang(n - 1000)
    if n < 1_000_000:
        return _terbilang(n // 1000) + " Ribu " + _terbilang(n % 1000)
    if n < 1_000_000_000:
        return _terbilang(n // 1_000_000) + " Juta " + _terbilang(n % 1_000_000)
    if n < 1_000_000_000_000:
        return _terbilang(n // 1_000_000_000) + " Miliar " + _terbilang(n % 1_000_000_000)
    return _terbilang(n // 1_000_000_000_000) + " Triliun " + _terbilang(n % 1_000_000_000_000)


def terbilang(value) -> str:
    n = to_int(value)
    if n == 0:
        return "Nol Rupiah"
    text = " ".join(_terbilang(n).split())
    return f"{text} Rupiah"


def as_dict(value, default=None) -> dict:
    """Parse JSON dict dengan aman (menangani double-encoded string)."""
    default = default if default is not None else {}
    if not value:
        return dict(default)
    if isinstance(value, dict):
        return value
    try:
        out = json.loads(value)
        if isinstance(out, str):
            out = json.loads(out)
        return out if isinstance(out, dict) else dict(default)
    except (TypeError, ValueError):
        return dict(default)
