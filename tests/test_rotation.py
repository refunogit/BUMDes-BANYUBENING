from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import UUID

import httpx

from app.auth.models import Session
from app.drive import DriveClient, DriveRotationService


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "begin_drive_rotation":
            return {
                "status": "OK",
                "run_id": str(UUID(int=1)),
                "current_year": 2028,
                "previous_year": 2027,
                "run_status": "RUNNING",
                "verification_status": "PENDING",
            }
        if name == "verify_rotation_recap":
            return {"status": "VERIFIED", "run_id": payload["p_run_id"]}
        if name == "get_rotation_delete_candidates":
            return {
                "run_id": payload["p_run_id"],
                "rows": [
                    {
                        "drive_file_id": "old-2026-file",
                        "fiscal_year": 2026,
                        "size_bytes": 1234,
                    }
                ],
            }
        if name == "mark_rotation_files_deleted":
            return {
                "status": "OK",
                "files_deleted_now": len(payload["p_drive_file_ids"]),
                "bytes_freed_now": 1234,
            }
        if name == "get_compaction_years":
            return {"current_year": 2028, "years": [2026]}
        if name == "prepare_year_compaction":
            return {
                "archive_type": "BUMDES_YEAR_COMPACTION",
                "fiscal_year": payload["p_year"],
                "accounts": [{"code": "1-100", "closing_balance": 1000}],
                "journals": [],
            }
        if name == "complete_year_compaction":
            return {
                "status": "COMPACTED",
                "fiscal_year": payload["p_year"],
                "deleted_journals": 1,
            }
        if name == "finish_drive_rotation":
            return {
                "status": "COMPLETED",
                "run_id": payload["p_run_id"],
                "files_deleted": 1,
                "bytes_freed": 1234,
                "compacted_years": payload["p_compacted_years"],
            }
        if name == "register_drive_file":
            return {"status": "OK", "id": str(UUID(int=50))}
        return {}


def test_first_open_rotation_verifies_deletes_then_compacts(tmp_path: Path) -> None:
    gateway = FakeGateway()
    session = Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=9),
        email="kasir@example.test",
    )
    service = DriveRotationService(gateway, session=session, device_id=UUID(int=10))  # type: ignore[arg-type]
    lpj = tmp_path / "lpj-2027.pdf"
    lpj.write_bytes(b"%PDF-1.4 LPJ-2027")
    lpj_md5 = hashlib.md5(lpj.read_bytes()).hexdigest()
    archive_uploaded = False
    deleted: list[str] = []
    upload_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal archive_uploaded, upload_count
        if request.method == "POST" and "upload" in str(request.url):
            upload_count += 1
            body = request.content.decode("utf-8", errors="ignore")
            if '"documentType":"YEAR_COMPACTION"' in body:
                archive_uploaded = True
                path = tmp_path / "arsip-2026.json"
                checksum = hashlib.md5(path.read_bytes()).hexdigest()
                return httpx.Response(
                    200,
                    json={
                        "id": "archive-2026",
                        "name": "arsip-2026.json",
                        "mimeType": "application/json",
                        "size": str(path.stat().st_size),
                        "md5Checksum": checksum,
                    },
                )
            return httpx.Response(
                200,
                json={
                    "id": "lpj-2027-drive",
                    "name": lpj.name,
                    "mimeType": "application/pdf",
                    "size": str(lpj.stat().st_size),
                    "md5Checksum": lpj_md5,
                },
            )
        if request.method == "GET":
            if request.url.path.endswith("/archive-2026"):
                path = tmp_path / "arsip-2026.json"
            else:
                path = lpj
            return httpx.Response(
                200,
                json={
                    "id": "file",
                    "size": str(path.stat().st_size),
                    "md5Checksum": hashlib.md5(path.read_bytes()).hexdigest(),
                    "trashed": False,
                },
            )
        if request.method == "DELETE":
            deleted.append(request.url.path.rsplit("/", 1)[-1])
            return httpx.Response(204)
        return httpx.Response(404, json={"error": "not found"})

    drive = DriveClient("token", transport=httpx.MockTransport(handler))
    result = service.run_first_open(
        current_year=2028,
        drive_client=drive,
        work_dir=tmp_path,
        previous_year_lpj_path=lpj,
    )

    assert result["status"] == "COMPLETED"
    assert result["previous_year"] == 2027
    assert result["compacted_years"] == [2026]
    assert deleted == ["old-2026-file"]
    assert archive_uploaded is True
    names = [name for name, _ in gateway.calls]
    assert names.index("verify_rotation_recap") < names.index("get_rotation_delete_candidates")
    assert names.index("mark_rotation_files_deleted") < names.index("complete_year_compaction")
    register_archives = [
        payload for name, payload in gateway.calls
        if name == "register_drive_file" and payload["p_category"] == "ARSIP"
    ]
    assert register_archives[0]["p_is_permanent"] is True
    assert register_archives[0]["p_verified"] is True
