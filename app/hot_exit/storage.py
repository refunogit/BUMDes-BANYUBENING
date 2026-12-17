"""Buffer lokal Hot Exit terenkripsi dan atomik.

File ini satu-satunya penyimpanan bisnis lokal yang diizinkan: draf dan workspace.
Kunci berasal dari Windows Credential Manager; tidak ada salinan plaintext.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class HotExitStorageError(RuntimeError):
    """Buffer lokal tidak dapat dibaca atau ditulis."""


class HotExitCorruptError(HotExitStorageError):
    """Buffer terenkripsi rusak atau memakai kunci berbeda."""


class EncryptedHotExitStore:
    magic = b"BUMDHE01"
    nonce_size = 12
    aad = b"BUMDes-Banyu-Bening/HotExit/v1"

    def __init__(self, path: str | Path, key: bytes) -> None:
        if len(key) != 32:
            raise ValueError("Kunci Hot Exit wajib 32 byte (AES-256).")
        self._path = Path(path)
        self._aesgcm = AESGCM(key)

    @property
    def path(self) -> Path:
        return self._path

    def load(self) -> dict[str, Any]:
        if not self._path.exists():
            return {}
        try:
            raw = self._path.read_bytes()
            if len(raw) < len(self.magic) + self.nonce_size + 16:
                raise HotExitCorruptError("Buffer Hot Exit terlalu pendek atau terpotong.")
            if not raw.startswith(self.magic):
                raise HotExitCorruptError("Format buffer Hot Exit tidak dikenali.")
            nonce_start = len(self.magic)
            nonce = raw[nonce_start : nonce_start + self.nonce_size]
            ciphertext = raw[nonce_start + self.nonce_size :]
            plaintext = self._aesgcm.decrypt(nonce, ciphertext, self.aad)
            data = json.loads(plaintext.decode("utf-8"))
            if not isinstance(data, dict):
                raise HotExitCorruptError("Isi buffer Hot Exit bukan objek.")
            return data
        except HotExitCorruptError:
            raise
        except (InvalidTag, ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise HotExitCorruptError("Buffer Hot Exit tidak dapat didekripsi.") from exc
        except OSError as exc:
            raise HotExitStorageError("Buffer Hot Exit tidak dapat dibaca.") from exc

    def save(self, state: dict[str, Any]) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            plaintext = json.dumps(
                state,
                ensure_ascii=False,
                separators=(",", ":"),
                sort_keys=True,
            ).encode("utf-8")
            nonce = os.urandom(self.nonce_size)
            encrypted = self._aesgcm.encrypt(nonce, plaintext, self.aad)
            payload = self.magic + nonce + encrypted
            descriptor, temporary_name = tempfile.mkstemp(
                dir=self._path.parent,
                prefix=f".{self._path.name}.",
                suffix=".tmp",
            )
            temporary_path = Path(temporary_name)
            try:
                with os.fdopen(descriptor, "wb") as handle:
                    handle.write(payload)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.chmod(temporary_path, 0o600)
                os.replace(temporary_path, self._path)
            finally:
                if temporary_path.exists():
                    temporary_path.unlink()
        except OSError as exc:
            raise HotExitStorageError("Buffer Hot Exit tidak dapat ditulis.") from exc

    def delete(self) -> None:
        try:
            self._path.unlink(missing_ok=True)
        except OSError as exc:
            raise HotExitStorageError("Buffer Hot Exit tidak dapat dihapus.") from exc
