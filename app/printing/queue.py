"""Antrean cetak lokal persisten, retry, dan pembersih temp.

Antrean sengaja tidak menyimpan token, device ID, draf, atau state workspace.
"""

from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Callable
from uuid import UUID, uuid4

from app.printing.receipts import ReceiptDocument

PrinterTransport = Callable[[bytes], None]


class PrintStatus(str, Enum):
    PENDING = "PENDING"
    PRINTING = "PRINTING"
    PRINTED = "PRINTED"
    FAILED = "FAILED"


@dataclass(slots=True)
class PrintJob:
    id: str
    document_type: str
    document_no: str
    duplicate: bool
    payload_file: str
    status: str = PrintStatus.PENDING.value
    attempts: int = 0
    created_at: float = 0.0
    updated_at: float = 0.0
    last_error: str | None = None


class PrintQueue:
    """Antrean single-writer dengan index JSON atomik dan payload .bin terpisah."""

    def __init__(self, directory: Path, *, stale_after_seconds: int = 300) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.index_path = self.directory / "queue.json"
        self.stale_after_seconds = stale_after_seconds
        self._lock = threading.RLock()
        if not self.index_path.exists():
            self._write([])

    def _read(self) -> list[PrintJob]:
        try:
            data = json.loads(self.index_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return []
        if not isinstance(data, list):
            return []
        jobs: list[PrintJob] = []
        for item in data:
            if isinstance(item, dict):
                try:
                    jobs.append(PrintJob(**item))
                except TypeError:
                    continue
        return jobs

    def _write(self, jobs: list[PrintJob]) -> None:
        temporary = self.index_path.with_suffix(".json.tmp")
        temporary.write_text(
            json.dumps([asdict(job) for job in jobs], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(temporary, self.index_path)

    def enqueue(
        self,
        document: ReceiptDocument,
        *,
        document_no: str = "",
        duplicate: bool = False,
    ) -> PrintJob:
        now = time.time()
        job_id = uuid4().hex
        payload_file = f"{int(now)}-{job_id}.bin"
        (self.directory / payload_file).write_bytes(document.escpos)
        job = PrintJob(
            id=job_id,
            document_type=document.kind.value,
            document_no=document_no,
            duplicate=duplicate,
            payload_file=payload_file,
            created_at=now,
            updated_at=now,
        )
        with self._lock:
            jobs = self._read()
            jobs.append(job)
            self._write(jobs)
        return job

    def claim_next(self) -> PrintJob | None:
        now = time.time()
        with self._lock:
            jobs = self._read()
            changed = False
            for job in jobs:
                if (
                    job.status == PrintStatus.PRINTING.value
                    and now - job.updated_at > self.stale_after_seconds
                ):
                    job.status = PrintStatus.PENDING.value
                    job.updated_at = now
                    changed = True
            for job in sorted(jobs, key=lambda item: (item.created_at, item.id)):
                if job.status == PrintStatus.PENDING.value:
                    job.status = PrintStatus.PRINTING.value
                    job.attempts += 1
                    job.updated_at = now
                    self._write(jobs)
                    return job
            if changed:
                self._write(jobs)
            return None

    def _update(self, job_id: str, **changes: object) -> PrintJob | None:
        with self._lock:
            jobs = self._read()
            for job in jobs:
                if job.id == job_id:
                    for key, value in changes.items():
                        setattr(job, key, value)
                    job.updated_at = time.time()
                    self._write(jobs)
                    return job
            return None

    def mark_printed(self, job_id: str) -> PrintJob | None:
        return self._update(job_id, status=PrintStatus.PRINTED.value, last_error=None)

    def mark_failed(self, job_id: str, error: str) -> PrintJob | None:
        return self._update(
            job_id,
            status=PrintStatus.FAILED.value,
            last_error=error[:500],
        )

    def retry(self, job_id: str) -> PrintJob | None:
        return self._update(job_id, status=PrintStatus.PENDING.value, last_error=None)

    def payload(self, job: PrintJob) -> bytes:
        return (self.directory / job.payload_file).read_bytes()

    def pending_count(self) -> int:
        return sum(
            job.status in {PrintStatus.PENDING.value, PrintStatus.FAILED.value}
            for job in self._read()
        )

    def purge_temp_older_than(self, seconds: int = 1800, *, now: float | None = None) -> int:
        """Hapus payload yang tidak lagi direferensikan job aktif.

        File `queue.json.tmp` yang basi dan payload PRINTED/FAILED lama boleh dibersihkan;
        status kegagalan terbaru tetap dipertahankan untuk diagnosis/retry.
        """
        current = now if now is not None else time.time()
        jobs = self._read()
        active_files = {
            job.payload_file
            for job in jobs
            if job.status in {PrintStatus.PENDING.value, PrintStatus.PRINTING.value}
        }
        protected_files = {
            job.payload_file
            for job in jobs
            if job.status == PrintStatus.FAILED.value and job.attempts < 5
        }
        removed = 0
        for path in self.directory.glob("*.bin"):
            if path.name in active_files or path.name in protected_files:
                continue
            try:
                if current - path.stat().st_mtime > seconds:
                    path.unlink()
                    removed += 1
            except FileNotFoundError:
                continue
        for temporary in self.directory.glob("*.tmp"):
            try:
                if current - temporary.stat().st_mtime > seconds:
                    temporary.unlink()
                    removed += 1
            except FileNotFoundError:
                continue
        return removed


class PrinterService:
    """Cetak satu dokumen dengan persist-dulu, lalu tandai hasil transport."""

    def __init__(
        self,
        queue: PrintQueue,
        transport: PrinterTransport | None = None,
        *,
        printer_name: str = "Thermal 58mm",
    ) -> None:
        self.queue = queue
        self.transport = transport
        self.printer_name = printer_name
        self.events: list[dict[str, object]] = []

    def submit(
        self,
        document: ReceiptDocument,
        *,
        document_no: str = "",
        duplicate: bool = False,
        print_immediately: bool = True,
    ) -> PrintJob:
        job = self.queue.enqueue(document, document_no=document_no, duplicate=duplicate)
        self.events.append(
            {
                "event": "QUEUED",
                "job_id": job.id,
                "document_no": document_no,
                "duplicate": duplicate,
                "at": datetime.now(timezone.utc).isoformat(),
            }
        )
        if print_immediately:
            self.process_next()
        return job

    def process_next(self) -> bool:
        job = self.queue.claim_next()
        if job is None:
            return False
        if self.transport is None:
            self.queue.mark_failed(job.id, "Printer belum dikonfigurasi.")
            self.events.append(
                {"event": "FAILED", "job_id": job.id, "error": "Printer belum dikonfigurasi."}
            )
            return True
        try:
            self.transport(self.queue.payload(job))
        except Exception as exc:  # driver printer dapat memunculkan exception apa pun
            self.queue.mark_failed(job.id, str(exc))
            self.events.append({"event": "FAILED", "job_id": job.id, "error": str(exc)})
            return True
        self.queue.mark_printed(job.id)
        self.events.append({"event": "PRINTED", "job_id": job.id})
        return True

    def retry(self, job_id: str) -> PrintJob | None:
        job = self.queue.retry(job_id)
        if job is not None:
            self.process_next()
        return job
