"""Klien Google Drive `drive.file` untuk unggah, verifikasi, dan hapus permanen."""

from __future__ import annotations

import hashlib
import json
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping
from uuid import uuid4

import httpx

DRIVE_API = "https://www.googleapis.com/drive/v3"
DRIVE_UPLOAD_API = "https://www.googleapis.com/upload/drive/v3"


class DriveError(RuntimeError):
    """Operasi Google Drive gagal."""


@dataclass(frozen=True, slots=True)
class DriveUploadResult:
    file_id: str
    name: str
    mime_type: str
    size_bytes: int
    checksum: str
    verified: bool


class DriveClient:
    def __init__(
        self,
        access_token: str,
        *,
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        if not access_token:
            raise ValueError("Token Drive wajib diisi.")
        self._token = access_token
        self._client = client or httpx.Client(timeout=60.0, transport=transport)

    def close(self) -> None:
        self._client.close()

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._access_token}"}

    @property
    def _access_token(self) -> str:
        return self._token

    @_access_token.setter
    def _access_token(self, value: str) -> None:
        self._token = value

    @staticmethod
    def _decode(response: httpx.Response) -> Mapping[str, Any]:
        if not response.is_success:
            raise DriveError(f"Drive HTTP {response.status_code}: {response.text[:500]}")
        if not response.content:
            return {}
        data = response.json()
        if not isinstance(data, Mapping):
            raise DriveError("Respons Drive tidak valid.")
        return data

    @staticmethod
    def md5_file(path: str | Path) -> str:
        digest = hashlib.md5()
        with Path(path).open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def ensure_folder(
        self,
        name: str,
        *,
        parent_id: str | None = None,
    ) -> str:
        escaped = name.replace("'", "\\'")
        query = (
            "mimeType='application/vnd.google-apps.folder' "
            f"and name='{escaped}' and trashed=false"
        )
        if parent_id:
            query += f" and '{parent_id}' in parents"
        response = self._client.get(
            f"{DRIVE_API}/files",
            params={"q": query, "fields": "files(id,name)", "pageSize": 1},
            headers=self._headers(),
        )
        data = self._decode(response)
        files = data.get("files", [])
        if isinstance(files, list) and files:
            return str(files[0]["id"])
        metadata: dict[str, Any] = {
            "name": name,
            "mimeType": "application/vnd.google-apps.folder",
        }
        if parent_id:
            metadata["parents"] = [parent_id]
        response = self._client.post(
            f"{DRIVE_API}/files",
            json=metadata,
            headers=self._headers(),
        )
        created = self._decode(response)
        return str(created["id"])

    def upload_file(
        self,
        path: str | Path,
        *,
        folder_id: str | None = None,
        fiscal_year: int,
        category: str,
        permanent: bool = False,
        app_properties: Mapping[str, Any] | None = None,
    ) -> DriveUploadResult:
        source = Path(path)
        data = source.read_bytes()
        mime_type = mimetypes.guess_type(source.name)[0] or "application/octet-stream"
        properties = {
            "bumdesStore": "BANYUBENING",
            "fiscalYear": str(fiscal_year),
            "category": category,
            "permanent": "true" if permanent else "false",
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        properties.update({key: str(value) for key, value in (app_properties or {}).items()})
        metadata: dict[str, Any] = {
            "name": source.name,
            "mimeType": mime_type,
            "appProperties": properties,
        }
        if folder_id:
            metadata["parents"] = [folder_id]

        boundary = f"bumdes-{uuid4().hex}"
        body = bytearray()
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(b"Content-Type: application/json; charset=UTF-8\r\n\r\n")
        body.extend(json.dumps(metadata, separators=(",", ":")).encode("utf-8"))
        body.extend(f"\r\n--{boundary}\r\n".encode())
        body.extend(f"Content-Type: {mime_type}\r\n\r\n".encode())
        body.extend(data)
        body.extend(f"\r\n--{boundary}--\r\n".encode())
        headers = self._headers()
        headers["Content-Type"] = f"multipart/related; boundary={boundary}"
        response = self._client.post(
            f"{DRIVE_UPLOAD_API}/files",
            params={
                "uploadType": "multipart",
                "fields": "id,name,mimeType,size,md5Checksum,appProperties",
            },
            content=bytes(body),
            headers=headers,
        )
        result = self._decode(response)
        uploaded_size = int(result.get("size", len(data)))
        checksum = str(result.get("md5Checksum", ""))
        verified = uploaded_size == len(data) and (
            not checksum or checksum == hashlib.md5(data).hexdigest()
        )
        return DriveUploadResult(
            file_id=str(result["id"]),
            name=str(result.get("name", source.name)),
            mime_type=str(result.get("mimeType", mime_type)),
            size_bytes=uploaded_size,
            checksum=checksum or hashlib.md5(data).hexdigest(),
            verified=verified,
        )

    def verify_file(self, file_id: str, local_path: str | Path) -> bool:
        source = Path(local_path)
        response = self._client.get(
            f"{DRIVE_API}/files/{file_id}",
            params={"fields": "id,size,md5Checksum,trashed"},
            headers=self._headers(),
        )
        metadata = self._decode(response)
        if metadata.get("trashed") is True:
            return False
        if int(metadata.get("size", -1)) != source.stat().st_size:
            return False
        remote_checksum = metadata.get("md5Checksum")
        if remote_checksum and remote_checksum != self.md5_file(source):
            return False
        return True

    def delete_permanent(self, file_id: str) -> None:
        response = self._client.delete(
            f"{DRIVE_API}/files/{file_id}",
            headers=self._headers(),
        )
        if response.status_code not in (200, 204):
            raise DriveError(f"Drive gagal menghapus permanen: HTTP {response.status_code}")