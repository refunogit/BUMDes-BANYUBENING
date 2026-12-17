"""Orkestrasi rotasi Drive first-open dan kompaksi tahun terverifikasi."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.drive import DriveClient
from app.reports.lpj import LPJProfile
from app.reports.lpj_service import LPJService
from app.reports.service import ReportService
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class RotationError(RuntimeError):
    """Rotasi Drive/kompaksi tidak dapat diselesaikan dengan aman."""


class DriveRotationService:
    def __init__(
        self,
        gateway: SupabaseGateway,
        *,
        session: Session,
        device_id: UUID,
    ) -> None:
        self._gateway = gateway
        self._context = RequestContext(
            access_token=session.access_token,
            device_id=device_id,
        )
        self.lpj = LPJService(gateway, session=session, device_id=device_id)
        self.reports = ReportService(gateway, session=session, device_id=device_id)

    def _rpc(self, name: str, payload: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        try:
            result = self._gateway.rpc(name, payload or {}, context=self._context)
        except SupabaseError as exc:
            raise RotationError(f"Server rotasi menolak {name}.") from exc
        if not isinstance(result, Mapping):
            raise RotationError(f"Respons {name} tidak valid.")
        return result

    def begin(
        self,
        *,
        current_year: int,
        trigger_type: str = "FIRST_OPEN",
    ) -> Mapping[str, Any]:
        return self._rpc(
            "begin_drive_rotation",
            {"p_current_year": current_year, "p_trigger_type": trigger_type},
        )

    def verify_previous_year_recap(
        self,
        *,
        run_id: UUID,
        drive_file_id: str,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "verify_rotation_recap",
            {"p_run_id": str(run_id), "p_drive_file_id": drive_file_id},
        )

    def delete_candidates(self, *, run_id: UUID) -> Mapping[str, Any]:
        return self._rpc(
            "get_rotation_delete_candidates",
            {"p_run_id": str(run_id)},
        )

    def mark_deleted(
        self,
        *,
        run_id: UUID,
        drive_file_ids: Sequence[str],
    ) -> Mapping[str, Any]:
        return self._rpc(
            "mark_rotation_files_deleted",
            {"p_run_id": str(run_id), "p_drive_file_ids": list(drive_file_ids)},
        )

    def compaction_years(self, *, current_year: int) -> list[int]:
        result = self._rpc(
            "get_compaction_years",
            {"p_current_year": current_year},
        )
        return [int(year) for year in result.get("years", [])]

    def prepare_compaction(
        self,
        *,
        year: int,
        current_year: int,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "prepare_year_compaction",
            {"p_year": year, "p_current_year": current_year},
        )

    def complete_compaction(
        self,
        *,
        year: int,
        current_year: int,
        archive_drive_file_id: str,
    ) -> Mapping[str, Any]:
        return self._rpc(
            "complete_year_compaction",
            {
                "p_year": year,
                "p_current_year": current_year,
                "p_archive_drive_file_id": archive_drive_file_id,
            },
        )

    def finish(
        self,
        *,
        run_id: UUID,
        compacted_years: Sequence[int],
    ) -> Mapping[str, Any]:
        return self._rpc(
            "finish_drive_rotation",
            {
                "p_run_id": str(run_id),
                "p_compacted_years": list(compacted_years),
            },
        )

    def history(self) -> Mapping[str, Any]:
        return self._rpc("get_rotation_history")

    def run_first_open(
        self,
        *,
        current_year: int,
        drive_client: DriveClient,
        work_dir: str | Path,
        profile: LPJProfile | None = None,
        previous_year_lpj_path: str | Path | None = None,
    ) -> Mapping[str, Any]:
        """Jalankan urutan wajib: tutup tahun → verifikasi rekap → hapus → kompaksi."""

        work = Path(work_dir)
        work.mkdir(parents=True, exist_ok=True)
        started = self.begin(current_year=current_year, trigger_type="FIRST_OPEN")
        run_id = UUID(str(started["run_id"]))
        previous_year = int(started["previous_year"])
        if started.get("run_status") == "COMPLETED":
            return {
                "status": "ALREADY_COMPLETED",
                "run_id": str(run_id),
                "current_year": current_year,
            }

        if started.get("verification_status") != "VERIFIED":
            lpj_path = Path(previous_year_lpj_path) if previous_year_lpj_path else (
                work / f"LPJ-{previous_year}.pdf"
            )
            if not lpj_path.exists():
                self.lpj.generate(
                    year=previous_year,
                    output_path=lpj_path,
                    profile=profile,
                )
            uploaded_lpj = self.lpj.upload(
                drive_client=drive_client,
                path=lpj_path,
                year=previous_year,
            )
            if not drive_client.verify_file(uploaded_lpj.file_id, lpj_path):
                raise RotationError("Verifikasi ulang LPJ tahun lalu di Drive gagal.")
            self.verify_previous_year_recap(
                run_id=run_id,
                drive_file_id=uploaded_lpj.file_id,
            )

        candidates = self.delete_candidates(run_id=run_id)
        candidate_rows = list(candidates.get("rows", []))
        deleted_ids: list[str] = []
        for row in candidate_rows:
            drive_file_id = str(row["drive_file_id"])
            drive_client.delete_permanent(drive_file_id)
            deleted_ids.append(drive_file_id)
        if deleted_ids:
            self.mark_deleted(run_id=run_id, drive_file_ids=deleted_ids)

        compacted_years: list[int] = []
        for year in self.compaction_years(current_year=current_year):
            archive = self.prepare_compaction(year=year, current_year=current_year)
            archive_path = work / f"arsip-{year}.json"
            archive_path.write_text(
                json.dumps(archive, ensure_ascii=False, indent=2, default=str),
                encoding="utf-8",
            )
            uploaded_archive = drive_client.upload_file(
                archive_path,
                fiscal_year=year,
                category="ARSIP",
                permanent=True,
                app_properties={
                    "documentType": "YEAR_COMPACTION",
                    "fiscalYear": str(year),
                },
            )
            if not uploaded_archive.verified or not drive_client.verify_file(
                uploaded_archive.file_id,
                archive_path,
            ):
                raise RotationError(f"Verifikasi arsip tahun {year} di Drive gagal.")
            self.reports.register_drive_file(
                drive_file_id=uploaded_archive.file_id,
                fiscal_year=year,
                category="ARSIP",
                file_name=uploaded_archive.name,
                mime_type=uploaded_archive.mime_type,
                size_bytes=uploaded_archive.size_bytes,
                checksum=uploaded_archive.checksum,
                is_permanent=True,
                metadata={"document_type": "YEAR_COMPACTION", "year": year},
                verified=True,
            )
            self.complete_compaction(
                year=year,
                current_year=current_year,
                archive_drive_file_id=uploaded_archive.file_id,
            )
            compacted_years.append(year)

        finished = self.finish(run_id=run_id, compacted_years=compacted_years)
        return {
            "status": finished.get("status", "COMPLETED"),
            "run_id": str(run_id),
            "current_year": current_year,
            "previous_year": previous_year,
            "files_deleted": len(deleted_ids),
            "compacted_years": compacted_years,
        }