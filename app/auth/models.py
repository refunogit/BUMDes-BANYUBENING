"""Model sesi, perangkat, dan hasil autentikasi."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import time
from typing import Any
from uuid import UUID


class AuthStatus(str, Enum):
    AUTHENTICATED = "AUTHENTICATED"
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    EMAIL_VERIFICATION_REQUIRED = "EMAIL_VERIFICATION_REQUIRED"
    DEVICE_LIMIT = "DEVICE_LIMIT"
    DEVICE_INVALID = "DEVICE_INVALID"


@dataclass(frozen=True, slots=True)
class Session:
    access_token: str
    refresh_token: str
    expires_at: int
    user_id: UUID
    email: str

    def is_expired(self, *, leeway_seconds: int = 60, now: float | None = None) -> bool:
        current = time.time() if now is None else now
        return current >= self.expires_at - leeway_seconds

    def to_dict(self) -> dict[str, Any]:
        return {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "expires_at": self.expires_at,
            "user_id": str(self.user_id),
            "email": self.email,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Session":
        return cls(
            access_token=str(data["access_token"]),
            refresh_token=str(data["refresh_token"]),
            expires_at=int(data["expires_at"]),
            user_id=UUID(str(data["user_id"])),
            email=str(data["email"]),
        )


@dataclass(frozen=True, slots=True)
class DeviceInfo:
    id: UUID
    computer_name: str
    device_label: str = ""
    last_seen_at: str = ""
    is_current: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Payload JSON untuk pywebview; UUID tidak dapat diserialisasi apa adanya."""

        return {
            "id": str(self.id),
            "computer_name": self.computer_name,
            "device_label": self.device_label,
            "last_seen_at": self.last_seen_at,
            "is_current": self.is_current,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DeviceInfo":
        return cls(
            id=UUID(str(data["id"])),
            computer_name=str(data.get("computer_name", "")),
            device_label=str(data.get("device_label", "")),
            last_seen_at=str(data.get("last_seen_at", "")),
            is_current=bool(data.get("is_current", False)),
        )


@dataclass(frozen=True, slots=True)
class DeviceRegistration:
    status: str
    device_id: UUID | None = None
    devices: tuple[DeviceInfo, ...] = field(default_factory=tuple)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DeviceRegistration":
        raw_id = data.get("device_id")
        return cls(
            status=str(data.get("status", "UNKNOWN")),
            device_id=UUID(str(raw_id)) if raw_id else None,
            devices=tuple(DeviceInfo.from_dict(item) for item in data.get("devices", [])),
        )


@dataclass(frozen=True, slots=True)
class AuthResult:
    status: AuthStatus
    message: str
    session: Session | None = None
    devices: tuple[DeviceInfo, ...] = field(default_factory=tuple)
    otp_status: str = ""

    @property
    def authenticated(self) -> bool:
        return self.status is AuthStatus.AUTHENTICATED and self.session is not None

    @property
    def pending_verification(self) -> bool:
        return self.status is AuthStatus.PENDING_VERIFICATION
