"""Utilitas waktu WIB, jam operasional, dan periode tutup buku."""
from __future__ import annotations

import calendar
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .config import TIMEZONE

TZ = ZoneInfo(TIMEZONE)
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
HARI_SINGKAT = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]
BULAN_SINGKAT = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def now() -> datetime:
    return datetime.now(TZ)


def now_str() -> str:
    return now().strftime("%Y-%m-%d %H:%M:%S")


def today_str() -> str:
    return now().strftime("%Y-%m-%d")


def today_label() -> str:
    n = now()
    return f"{HARI[n.weekday()]}, {n.day} {BULAN[n.month - 1]} {n.year}"


def parse_dt(value: str | None) -> datetime:
    if not value:
        return now()
    value = value.strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y"):
        try:
            return datetime.strptime(value[:len(value)], fmt).replace(tzinfo=TZ)
        except ValueError:
            continue
    return now()


def fmt_dt_id(value: str, with_seconds: bool = False) -> str:
    dt = parse_dt(value)
    fmt = "%d/%m/%Y %H:%M:%S" if with_seconds else "%d/%m/%Y %H:%M"
    return dt.strftime(fmt)


def hari_tanggal(value: str | None = None) -> str:
    dt = parse_dt(value) if value else now()
    return f"{HARI[dt.weekday()]}, {dt.day} {BULAN[dt.month - 1]} {dt.year}"


def in_operational_hours(value: str | datetime, start: str = "08:00", end: str = "15:00") -> bool:
    dt = parse_dt(value) if isinstance(value, str) else value
    hhmm = dt.strftime("%H:%M")
    return start <= hhmm <= end


def month_bounds(year: int, month: int) -> tuple[str, str]:
    last = calendar.monthrange(year, month)[1]
    return (f"{year:04d}-{month:02d}-01", f"{year:04d}-{month:02d}-{last:02d}")


def year_bounds(year: int) -> tuple[str, str]:
    return (f"{year:04d}-01-01", f"{year:04d}-12-31")


def last_day_of_month(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def period_label(period: str) -> str:
    """'2026-12' -> 'Desember 2026'."""
    try:
        year, month = period.split("-")
        return f"{BULAN[int(month) - 1]} {year}"
    except Exception:
        return period


def add_months(year: int, month: int, delta: int) -> tuple[int, int]:
    total = year * 12 + (month - 1) + delta
    return total // 12, total % 12 + 1


def next_month_start(dt: datetime) -> datetime:
    y, m = add_months(dt.year, dt.month, 1)
    return datetime(y, m, 1, tzinfo=TZ)


def prev_month(dt: datetime) -> datetime:
    y, m = add_months(dt.year, dt.month, -1)
    return datetime(y, m, 1, tzinfo=TZ)


def month_end_dt(year: int, month: int, hour: int = 23, minute: int = 59) -> datetime:
    return datetime(year, month, last_day_of_month(year, month), hour, minute, tzinfo=TZ)


def last_n_months(n: int = 12) -> list[tuple[int, int]]:
    n_now = now()
    out = []
    for i in range(n - 1, -1, -1):
        out.append(add_months(n_now.year, n_now.month, -i))
    return out


def duration_label(seconds: float) -> str:
    seconds = int(max(0, seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h} jam {m} menit"
    return f"{m} menit"
