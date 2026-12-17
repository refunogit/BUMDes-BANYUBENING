"""Layanan LPJ: sumber 28 halaman, PDF F4, unggah, dan metadata Drive."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.drive import DriveClient, DriveUploadResult
from app.reports.lpj import LPJProfile, generate_lpj_pdf
from app.reports.service import ReportError, ReportService
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class LPJService:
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
        self.reports = ReportService(gateway, session=session, device_id=device_id)

    def bundle(self, *, year: int) -> Mapping[str, Any]:
        try:
            result = self._gateway.rpc(
                "get_lpj_bundle",
                {"p_year": year},
                context=self._context,
            )
        except SupabaseError as exc:
            raise ReportError("Server LPJ menolak get_lpj_bundle.") from exc
        if not isinstance(result, Mapping):
            raise ReportError("Respons get_lpj_bundle tidak valid.")
        if int(result.get("page_count", 0)) != 28:
            raise ReportError("Struktur LPJ server tidak 28 halaman.")
        return result

    def generate(
        self,
        *,
        year: int,
        output_path: str | Path,
        profile: LPJProfile | None = None,
    ) -> Path:
        return generate_lpj_pdf(
            output_path,
            bundle=self.bundle(year=year),
            profile=profile,
        )

    def upload(
        self,
        *,
        drive_client: DriveClient,
        path: str | Path,
        year: int,
        folder_id: str | None = None,
    ) -> DriveUploadResult:
        uploaded = drive_client.upload_file(
            path,
            folder_id=folder_id,
            fiscal_year=year,
            category="LAPORAN",
            permanent=False,
            app_properties={"documentType": "LPJ", "pages": "28"},
        )
        if not uploaded.verified:
            raise ReportError("Verifikasi ukuran/checksum LPJ di Drive gagal.")
        self.reports.register_drive_file(
            drive_file_id=uploaded.file_id,
            fiscal_year=year,
            category="LAPORAN",
            file_name=uploaded.name,
            mime_type=uploaded.mime_type,
            size_bytes=uploaded.size_bytes,
            checksum=uploaded.checksum,
            metadata={"document_type": "LPJ", "pages": 28, "year": year},
            verified=True,
        )
        return uploaded