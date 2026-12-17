from __future__ import annotations

import json
import os
from pathlib import Path
from uuid import UUID

from app.auth.models import Session
from app.maintenance import CleanerRoots, LocalCacheCleaner
from app.maintenance.service import ServerCleanerService


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "run_server_cleaner":
            return {"status": "COMPLETED", "notifications_deleted": 1, "drafts_deleted": 2}
        if name == "record_cleaner_run":
            return {"status": "OK", "run_id": str(UUID(int=1))}
        if name == "get_cleaner_status":
            return {
                "interval_minutes": 30,
                "last_run": {"bytes_freed": payload.get("bytes", 0)},
                "protected": ["token sesi", "device_id"],
            }
        return {}


def make_roots(tmp_path: Path) -> CleanerRoots:
    roots = CleanerRoots(
        temp=tmp_path / "temp",
        image_cache=tmp_path / "images",
        webview_cache=tmp_path / "webview",
        logs=tmp_path / "logs",
        orphan_drafts=tmp_path / "drafts",
    )
    for path in (
        roots.temp,
        roots.image_cache,
        roots.webview_cache,
        roots.logs,
        roots.orphan_drafts,
    ):
        path.mkdir(parents=True)
    return roots


def write_old(path: Path, data: bytes, *, now: float, age: int = 3600) -> None:
    path.write_bytes(data)
    timestamp = now - age
    os.utime(path, (timestamp, timestamp))


def test_local_cleaner_honors_age_protected_busy_and_cache_limit(tmp_path: Path) -> None:
    now = 2_000_000_000.0
    roots = make_roots(tmp_path)
    old_temp = roots.temp / "old.tmp"
    new_temp = roots.temp / "new.tmp"
    write_old(old_temp, b"x" * 100, now=now)
    write_old(new_temp, b"y" * 50, now=now, age=60)
    old_log = roots.logs / "old.log"
    write_old(old_log, b"z" * 200, now=now)

    protected = tmp_path / "session.token"
    protected.write_text("secret")
    hot_exit = tmp_path / "hot-exit.bin"
    hot_exit.write_bytes(b"active")

    old_image = roots.image_cache / "old.png"
    new_image = roots.image_cache / "new.png"
    write_old(old_image, b"a" * 600, now=now, age=500)
    write_old(new_image, b"b" * 600, now=now, age=100)

    (roots.orphan_drafts / "active.json").write_text(
        json.dumps({"status": "DRAFT", "is_active": True})
    )
    (roots.orphan_drafts / "posted.json").write_text(
        json.dumps({"status": "POSTED", "is_active": False})
    )
    (roots.orphan_drafts / "cancelled.json").write_text(
        json.dumps({"status": "CANCELLED"})
    )

    cleaner = LocalCacheCleaner(
        roots,
        protected_paths=(protected, hot_exit),
        cache_limit_bytes=700,
        clock=lambda: now,
    )
    assert cleaner.is_due() is True
    report = cleaner.run(reason="TEST")

    assert report.status == "COMPLETED"
    assert not old_temp.exists()
    assert new_temp.exists()
    assert not old_log.exists()
    assert protected.read_text() == "secret"
    assert hot_exit.read_bytes() == b"active"
    assert not old_image.exists()
    assert new_image.exists()
    assert report.cache_bytes_remaining == 600
    assert (roots.orphan_drafts / "active.json").exists()
    assert not (roots.orphan_drafts / "posted.json").exists()
    assert not (roots.orphan_drafts / "cancelled.json").exists()
    assert report.orphan_drafts_deleted == 2
    assert report.bytes_freed >= 100 + 200 + 600
    assert report.files_deleted >= 5
    assert cleaner.is_due() is False
    assert cleaner.run_if_due() is None
    assert "token sesi" in cleaner.status()["protected"]

    later = LocalCacheCleaner(roots, clock=lambda: now)
    later.last_run_at = now - 1800
    assert later.is_due() is True


def test_cleaner_skips_when_printing_or_uploading(tmp_path: Path) -> None:
    roots = make_roots(tmp_path)
    old = roots.temp / "print.tmp"
    write_old(old, b"print", now=2_000_000_000.0)
    cleaner = LocalCacheCleaner(
        roots,
        busy=lambda: True,
        clock=lambda: 2_000_000_000.0,
    )
    report = cleaner.run(reason="AUTO_30_MINUTES")

    assert report.status == "SKIPPED_BUSY"
    assert report.skipped_busy is True
    assert old.exists()


def test_server_cleaner_service_contract() -> None:
    gateway = FakeGateway()
    session = Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=2),
        email="kasir@example.test",
    )
    service = ServerCleanerService(gateway, session=session, device_id=UUID(int=3))  # type: ignore[arg-type]

    assert service.run_server_cleaner()["notifications_deleted"] == 1
    assert service.record_local_run(
        files_deleted=5,
        bytes_freed=1024,
        details={"skipped_locked": 1},
    )["status"] == "OK"
    assert service.status()["interval_minutes"] == 30
    assert gateway.calls[1][1] == {
        "p_files_deleted": 5,
        "p_bytes_freed": 1024,
        "p_status": "COMPLETED",
        "p_details": {"skipped_locked": 1},
    }
