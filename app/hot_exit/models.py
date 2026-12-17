"""Model draf Hot Exit dan workspace pemulihan."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4


KNOWN_PAGES = {
    "cashier",
    "dashboard",
    "pos",
    "payment",
    "hold",
    "catalog",
    "product_form",
    "history",
    "receivables",
    "reports",
    "coa",
    "tax_lpj",
    "settings",
    "printer",
    "profile_logo",
    "drive_rotation",
    "cache_diagnostics",
    "notifications",
    "devices",
    "onboarding",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class DraftRecord:
    id: UUID
    draft_type: str
    title: str
    payload: dict[str, Any]
    remote_version: int = 0
    local_revision: int = 0
    dirty: bool = True
    conflicted: bool = False
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": str(self.id),
            "draft_type": self.draft_type,
            "title": self.title,
            "payload": self.payload,
            "remote_version": self.remote_version,
            "local_revision": self.local_revision,
            "dirty": self.dirty,
            "conflicted": self.conflicted,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DraftRecord":
        return cls(
            id=UUID(str(data["id"])),
            draft_type=str(data.get("draft_type", "UNKNOWN")),
            title=str(data.get("title", "")),
            payload=dict(data.get("payload") or {}),
            remote_version=int(data.get("remote_version", 0)),
            local_revision=int(data.get("local_revision", 0)),
            dirty=bool(data.get("dirty", False)),
            conflicted=bool(data.get("conflicted", False)),
            updated_at=str(data.get("updated_at") or utc_now_iso()),
        )

    @classmethod
    def from_remote(cls, data: dict[str, Any], *, local_revision: int = 0) -> "DraftRecord":
        return cls(
            id=UUID(str(data["id"])),
            draft_type=str(data.get("draft_type", "UNKNOWN")),
            title=str(data.get("title", "")),
            payload=dict(data.get("payload") or {}),
            remote_version=int(data.get("version", 0)),
            local_revision=local_revision,
            dirty=False,
            conflicted=False,
            updated_at=str(data.get("updated_at") or utc_now_iso()),
        )

    def copy(self) -> "DraftRecord":
        return DraftRecord.from_dict(self.to_dict())


@dataclass(slots=True)
class WorkspaceState:
    active_page: str = "cashier"
    active_draft_id: UUID | None = None
    tabs: list[dict[str, Any]] = field(default_factory=list)
    focus_state: dict[str, Any] = field(default_factory=dict)
    cursor_state: dict[str, Any] = field(default_factory=dict)
    dirty: bool = False
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "active_page": self.active_page,
            "active_draft_id": str(self.active_draft_id) if self.active_draft_id else None,
            "tabs": self.tabs,
            "focus_state": self.focus_state,
            "cursor_state": self.cursor_state,
            "dirty": self.dirty,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "WorkspaceState":
        raw_draft_id = data.get("active_draft_id")
        return cls(
            active_page=str(data.get("active_page") or "cashier"),
            active_draft_id=UUID(str(raw_draft_id)) if raw_draft_id else None,
            tabs=list(data.get("tabs") or []),
            focus_state=dict(data.get("focus_state") or {}),
            cursor_state=dict(data.get("cursor_state") or {}),
            dirty=bool(data.get("dirty", False)),
            updated_at=str(data.get("updated_at") or utc_now_iso()),
        )

    @classmethod
    def from_remote(cls, data: dict[str, Any]) -> "WorkspaceState":
        return cls(
            active_page=str(data.get("active_page") or "cashier"),
            active_draft_id=(
                UUID(str(data["active_draft_id"])) if data.get("active_draft_id") else None
            ),
            tabs=list(data.get("tabs") or []),
            focus_state=dict(data.get("focus_state") or {}),
            cursor_state=dict(data.get("cursor_state") or {}),
            dirty=False,
            updated_at=str(data.get("updated_at") or utc_now_iso()),
        )


@dataclass(slots=True)
class DraftConflict:
    draft_id: UUID
    local: DraftRecord
    remote: DraftRecord | None
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "draft_id": str(self.draft_id),
            "local": self.local.to_dict(),
            "remote": self.remote.to_dict() if self.remote else None,
            "reason": self.reason,
        }


@dataclass(slots=True)
class HotExitState:
    drafts: dict[UUID, DraftRecord] = field(default_factory=dict)
    workspace: WorkspaceState = field(default_factory=WorkspaceState)
    saved_at: str = field(default_factory=utc_now_iso)
    schema_version: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "saved_at": self.saved_at,
            "workspace": self.workspace.to_dict(),
            "drafts": {str(key): value.to_dict() for key, value in self.drafts.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "HotExitState":
        drafts: dict[UUID, DraftRecord] = {}
        for key, value in dict(data.get("drafts") or {}).items():
            record = DraftRecord.from_dict(value)
            drafts[UUID(str(key))] = record
        return cls(
            drafts=drafts,
            workspace=WorkspaceState.from_dict(dict(data.get("workspace") or {})),
            saved_at=str(data.get("saved_at") or utc_now_iso()),
            schema_version=int(data.get("schema_version", 1)),
        )


@dataclass(frozen=True, slots=True)
class RestoreResult:
    active_page: str
    workspace: WorkspaceState
    drafts: tuple[DraftRecord, ...]
    conflicts: tuple[DraftConflict, ...]
    fell_back_to_cashier: bool = False


def new_draft_id() -> UUID:
    return uuid4()
