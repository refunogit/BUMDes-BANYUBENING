"""State global shell: offline guard, Kunci Layar, dan pemulihan sinkron."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

DEFAULT_IDLE_LOCK_MINUTES = 15
MIN_IDLE_LOCK_MINUTES = 1


class ShellLockedError(RuntimeError):
    """Aksi resmi ditolak karena offline atau layar terkunci."""


@dataclass(slots=True)
class OfflineGuard:
    online: bool = True
    banner_visible: bool = False
    banner_message: str = ""
    sync_pending: bool = False
    recovery_count: int = 0

    @property
    def save_locked(self) -> bool:
        return not self.online

    def set_online(self, online: bool) -> dict[str, Any]:
        online = bool(online)
        changed = online != self.online
        recovered = online and not self.online
        self.online = online
        self.banner_visible = not online
        self.banner_message = (
            "Mode offline — simpan/posting dikunci; ketikan aman di draf lokal."
            if not online
            else ""
        )
        if not online:
            self.sync_pending = True
        if recovered:
            self.recovery_count += 1
        return {
            "online": self.online,
            "changed": changed,
            "recovered": recovered,
            "save_locked": self.save_locked,
            "sync_pending": self.sync_pending,
            "banner_visible": self.banner_visible,
            "banner_message": self.banner_message,
        }

    def mark_synced(self) -> None:
        self.sync_pending = False

    def require_online(self, action: str = "Simpan/posting") -> None:
        if not self.online:
            raise ShellLockedError(
                f"{action} terkunci saat offline. Draf lokal tetap aman dan akan disinkronkan."
            )


@dataclass(slots=True)
class LockScreenController:
    idle_limit_minutes: int = DEFAULT_IDLE_LOCK_MINUTES
    locked: bool = False
    lock_reason: str = ""
    idle_seconds: float = 0.0
    failed_attempts: int = 0
    _verifier: Callable[[str], bool] | None = field(default=None, repr=False)

    def set_idle_limit(self, minutes: int) -> int:
        self.idle_limit_minutes = max(MIN_IDLE_LOCK_MINUTES, int(minutes))
        return self.idle_limit_minutes

    def register_activity(self) -> None:
        self.idle_seconds = 0.0

    def lock(self, reason: str = "Dikunci pengguna") -> dict[str, Any]:
        self.locked = True
        self.lock_reason = reason
        return self.state()

    def unlock(self, secret: str) -> bool:
        if not self.locked:
            return True
        valid = bool(secret) and self._verifier is not None and self._verifier(secret)
        if not valid:
            self.failed_attempts += 1
            return False
        self.locked = False
        self.lock_reason = ""
        self.failed_attempts = 0
        self.register_activity()
        return True

    def tick_idle(self, elapsed_seconds: float) -> bool:
        if self.locked:
            return False
        self.idle_seconds += max(0.0, elapsed_seconds)
        if self.idle_seconds >= self.idle_limit_minutes * 60:
            self.lock(f"Terkunci otomatis setelah {self.idle_limit_minutes} menit")
            return True
        return False

    def require_unlocked(self) -> None:
        if self.locked:
            raise ShellLockedError("Buka Kunci Layar sebelum menyimpan atau posting.")

    def state(self) -> dict[str, Any]:
        return {
            "locked": self.locked,
            "lock_reason": self.lock_reason,
            "idle_limit_minutes": self.idle_limit_minutes,
            "idle_seconds": round(self.idle_seconds, 1),
            "failed_attempts": self.failed_attempts,
        }


@dataclass(slots=True)
class GlobalShell:
    offline: OfflineGuard = field(default_factory=OfflineGuard)
    lock_screen: LockScreenController = field(default_factory=LockScreenController)

    def set_online(self, online: bool) -> dict[str, Any]:
        result = self.offline.set_online(online)
        return {**result, "lock": self.lock_screen.state()}

    def require_official_write(self, action: str = "Simpan/posting") -> None:
        self.offline.require_online(action)
        self.lock_screen.require_unlocked()

    def recover(self, sync: Callable[[], bool] | None = None) -> dict[str, Any]:
        if not self.offline.online:
            return {"status": "OFFLINE", "synced": False}
        if self.offline.sync_pending and sync is not None:
            if not sync():
                return {"status": "SYNC_PENDING", "synced": False}
            self.offline.mark_synced()
        return {"status": "ONLINE", "synced": True}

    def state(self) -> dict[str, Any]:
        return {
            "online": self.offline.online,
            "offline_banner_visible": self.offline.banner_visible,
            "offline_banner_message": self.offline.banner_message,
            "sync_pending": self.offline.sync_pending,
            "save_locked": self.offline.save_locked or self.lock_screen.locked,
            "lock": self.lock_screen.state(),
        }