"""Penyimpanan kredensial di brankas sistem operasi.

Implementasi produksi memakai keyring backend Windows Credential Manager. Tidak
ada fallback ke file teks. Implementasi memori hanya untuk pengujian.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import json
from typing import Any
from uuid import UUID, uuid4

from app.auth.models import Session


class CredentialStoreError(RuntimeError):
    """Brankas kredensial tidak tersedia atau datanya rusak."""


class CredentialStore(ABC):
    service_name = "BUMDesBanyuBening"
    session_key = "session"
    device_key = "device"

    @abstractmethod
    def _set(self, key: str, value: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def _get(self, key: str) -> str | None:
        raise NotImplementedError

    @abstractmethod
    def _delete(self, key: str) -> None:
        raise NotImplementedError

    def save_session(self, session: Session) -> None:
        self._set(self.session_key, json.dumps(session.to_dict(), separators=(",", ":")))

    def load_session(self) -> Session | None:
        raw = self._get(self.session_key)
        if not raw:
            return None
        try:
            data: dict[str, Any] = json.loads(raw)
            return Session.from_dict(data)
        except (ValueError, TypeError, KeyError) as exc:
            raise CredentialStoreError("Data sesi di Credential Manager tidak valid.") from exc

    def clear_session(self) -> None:
        self._delete(self.session_key)

    def get_or_create_device_id(self) -> UUID:
        raw = self._get(self.device_key)
        if raw:
            try:
                return UUID(raw)
            except ValueError as exc:
                raise CredentialStoreError("device_id di Credential Manager tidak valid.") from exc
        device_id = uuid4()
        self._set(self.device_key, str(device_id))
        return device_id

    def clear_device_id(self) -> None:
        self._delete(self.device_key)


class WindowsCredentialStore(CredentialStore):
    """Windows Credential Manager melalui backend keyring native."""

    def __init__(self) -> None:
        try:
            import keyring
        except ImportError as exc:
            raise CredentialStoreError("Paket keyring belum terpasang.") from exc
        self._keyring = keyring
        backend = keyring.get_keyring()
        if backend.priority <= 0:
            raise CredentialStoreError("Backend Credential Manager tidak tersedia.")

    def _set(self, key: str, value: str) -> None:
        try:
            self._keyring.set_password(self.service_name, key, value)
        except Exception as exc:  # keyring dapat melempar error backend apa pun
            raise CredentialStoreError("Gagal menulis ke Credential Manager.") from exc

    def _get(self, key: str) -> str | None:
        try:
            return self._keyring.get_password(self.service_name, key)
        except Exception as exc:
            raise CredentialStoreError("Gagal membaca Credential Manager.") from exc

    def _delete(self, key: str) -> None:
        try:
            self._keyring.delete_password(self.service_name, key)
        except Exception as exc:
            # Menghapus sesi yang sudah tidak ada bersifat idempoten.
            if exc.__class__.__name__.lower().endswith("notfound"):
                return
            raise CredentialStoreError("Gagal menghapus Credential Manager.") from exc


class InMemoryCredentialStore(CredentialStore):
    """Credential store nonpersisten khusus pengujian."""

    def __init__(self) -> None:
        self._values: dict[str, str] = {}

    def _set(self, key: str, value: str) -> None:
        self._values[key] = value

    def _get(self, key: str) -> str | None:
        return self._values.get(key)

    def _delete(self, key: str) -> None:
        self._values.pop(key, None)
