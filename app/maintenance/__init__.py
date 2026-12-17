"""Cache cleaner lokal 30 menit dengan daftar protected read-only."""

from __future__ import annotations

import gc
import json
import os
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_INTERVAL_SECONDS = 30 * 60
DEFAULT_CACHE_LIMIT_BYTES = 20 * 1024 * 1024
PROTECTED_LABELS = (
    "token sesi",
    "device_id",
    "buffer draf Hot Exit aktif",
    "catatan halaman/tab terakhir",
)


@dataclass(frozen=True, slots=True)
class CleanerRoots:
    temp: Path
    image_cache: Path
    webview_cache: Path
    logs: Path
    orphan_drafts: Path


@dataclass(slots=True)
class CleanerReport:
    status: str
    started_at: str
    completed_at: str
    files_deleted: int = 0
    bytes_freed: int = 0
    skipped_busy: bool = False
    skipped_locked: int = 0
    orphan_drafts_deleted: int = 0
    cache_bytes_remaining: int = 0
    protected: tuple[str, ...] = PROTECTED_LABELS
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "files_deleted": self.files_deleted,
            "bytes_freed": self.bytes_freed,
            "skipped_busy": self.skipped_busy,
            "skipped_locked": self.skipped_locked,
            "orphan_drafts_deleted": self.orphan_drafts_deleted,
            "cache_bytes_remaining": self.cache_bytes_remaining,
            "protected": list(self.protected),
            "details": self.details,
        }


class LocalCacheCleaner:
    """Pembersih defensif: hanya root yang didaftarkan, tidak pernah protected."""

    def __init__(
        self,
        roots: CleanerRoots,
        *,
        protected_paths: tuple[str | Path, ...] = (),
        interval_seconds: int = DEFAULT_INTERVAL_SECONDS,
        cache_limit_bytes: int = DEFAULT_CACHE_LIMIT_BYTES,
        busy: Callable[[], bool] | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.roots = roots
        self.protected_paths = tuple(Path(path).resolve() for path in protected_paths)
        self.interval_seconds = interval_seconds
        self.cache_limit_bytes = cache_limit_bytes
        self._busy = busy or (lambda: False)
        self._clock = clock or time.time
        self.last_run_at: float | None = None
        self.last_report: CleanerReport | None = None

    def is_due(self, *, now: float | None = None) -> bool:
        if self.last_run_at is None:
            return True
        current = self._clock() if now is None else now
        return current - self.last_run_at >= self.interval_seconds

    def _is_protected(self, path: Path) -> bool:
        resolved = path.resolve()
        for protected in self.protected_paths:
            if resolved == protected or protected in resolved.parents:
                return True
        return False

    def _safe_unlink(self, path: Path, report: CleanerReport) -> bool:
        if self._is_protected(path) or not path.is_file():
            return False
        try:
            # Windows: file terkunci biasanya gagal dibuka untuk append.
            with path.open("a+b"):
                pass
            size = path.stat().st_size
            path.unlink()
        except OSError:
            report.skipped_locked += 1
            return False
        report.files_deleted += 1
        report.bytes_freed += size
        return True

    def _iter_files(self, root: Path) -> list[Path]:
        if not root.exists():
            return []
        return [path for path in root.rglob("*") if path.is_file()]

    def _clean_expired(self, root: Path, cutoff: float, report: CleanerReport) -> None:
        for path in self._iter_files(root):
            if self._is_protected(path):
                continue
            try:
                if path.stat().st_mtime <= cutoff:
                    self._safe_unlink(path, report)
            except OSError:
                report.skipped_locked += 1

    def _trim_cache(self, root: Path, report: CleanerReport) -> int:
        files = []
        for path in self._iter_files(root):
            if self._is_protected(path):
                continue
            try:
                files.append((path.stat().st_mtime, path.stat().st_size, path))
            except OSError:
                report.skipped_locked += 1
        total = sum(size for _, size, _ in files)
        # Terlama lebih dulu; berhenti setelah di bawah batas kecil.
        for _, size, path in sorted(files, key=lambda item: item[0]):
            if total <= self.cache_limit_bytes:
                break
            if self._safe_unlink(path, report):
                total -= size
        return total

    def _clean_orphan_drafts(self, report: CleanerReport) -> None:
        for path in self._iter_files(self.roots.orphan_drafts):
            if self._is_protected(path) or path.suffix.lower() != ".json":
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                report.skipped_locked += 1
                continue
            if not isinstance(data, Mapping):
                continue
            status = str(data.get("status", "")).upper()
            orphaned = (
                data.get("is_active") is False
                or data.get("posted_at") is not None
                or data.get("discarded_at") is not None
                or status in {"POSTED", "CANCELLED", "CANCELED", "VOID"}
            )
            if orphaned and self._safe_unlink(path, report):
                report.orphan_drafts_deleted += 1

    def run(self, *, reason: str = "MANUAL") -> CleanerReport:
        started = datetime.fromtimestamp(self._clock(), timezone.utc).isoformat()
        if self._busy():
            report = CleanerReport(
                status="SKIPPED_BUSY",
                started_at=started,
                completed_at=started,
                skipped_busy=True,
                details={"reason": reason},
            )
            self.last_report = report
            return report

        report = CleanerReport(
            status="COMPLETED",
            started_at=started,
            completed_at=started,
            details={"reason": reason},
        )
        cutoff = self._clock() - self.interval_seconds
        self._clean_expired(self.roots.temp, cutoff, report)
        self._clean_expired(self.roots.logs, cutoff, report)
        self._clean_orphan_drafts(report)
        remaining_images = self._trim_cache(self.roots.image_cache, report)
        remaining_webview = self._trim_cache(self.roots.webview_cache, report)
        report.cache_bytes_remaining = remaining_images + remaining_webview
        report.details["memory_released_objects"] = gc.collect()
        report.completed_at = datetime.fromtimestamp(self._clock(), timezone.utc).isoformat()
        self.last_run_at = self._clock()
        self.last_report = report
        return report

    def run_if_due(self) -> CleanerReport | None:
        if not self.is_due():
            return None
        return self.run(reason="AUTO_30_MINUTES")

    def status(self) -> Mapping[str, Any]:
        return {
            "interval_minutes": self.interval_seconds // 60,
            "last_run_at": self.last_run_at,
            "last_report": self.last_report.to_dict() if self.last_report else None,
            "protected": list(PROTECTED_LABELS),
        }