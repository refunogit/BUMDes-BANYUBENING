"""Layanan Hot Exit: buffer lokal cepat, sinkronisasi debounce, dan konflik versi."""

from __future__ import annotations

from collections.abc import Mapping
import threading
import time
from typing import Any
from uuid import UUID

from app.auth.models import Session
from app.hot_exit.models import (
    DraftConflict,
    DraftRecord,
    HotExitState,
    KNOWN_PAGES,
    RestoreResult,
    WorkspaceState,
    new_draft_id,
    utc_now_iso,
)
from app.hot_exit.storage import EncryptedHotExitStore
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


class HotExitError(RuntimeError):
    """Kesalahan umum Hot Exit."""


class DraftNotPosted(HotExitError):
    """Draf tidak boleh dihapus karena belum ada posting resmi."""


class HotExitService:
    def __init__(
        self,
        storage: EncryptedHotExitStore,
        *,
        gateway: SupabaseGateway | None,
        session: Session | None,
        device_id: UUID,
        auto_start: bool = True,
        local_delay_seconds: float = 0.01,
        remote_debounce_seconds: float = 1.25,
        clock=time.monotonic,
    ) -> None:
        if not 0 < local_delay_seconds <= 0.05:
            raise ValueError("Buffer lokal harus sekitar 10 ms dan tidak lebih dari 50 ms.")
        if not 1.0 <= remote_debounce_seconds <= 2.0:
            raise ValueError("Debounce remote wajib berada di rentang 1–2 detik.")

        self._storage = storage
        self._gateway = gateway
        self._session = session
        self._device_id = device_id
        self._local_delay = local_delay_seconds
        self._remote_delay = remote_debounce_seconds
        self._clock = clock
        self._lock = threading.RLock()
        self._condition = threading.Condition(self._lock)
        self._state = HotExitState.from_dict(storage.load())
        self._conflicts: dict[UUID, DraftConflict] = {}
        self._local_due_at: float | None = None
        self._remote_due_at: float | None = None
        self._local_dirty = bool(self._state.drafts) or self._state.workspace.dirty
        self._stop = False
        self._last_sync_error: str | None = None
        self._worker: threading.Thread | None = None

        if auto_start:
            self._worker = threading.Thread(
                target=self._run,
                name="hot-exit-sync",
                daemon=True,
            )
            self._worker.start()

    @property
    def last_sync_error(self) -> str | None:
        return self._last_sync_error

    @property
    def local_due_at(self) -> float | None:
        return self._local_due_at

    @property
    def remote_due_at(self) -> float | None:
        return self._remote_due_at

    @property
    def conflicts(self) -> tuple[DraftConflict, ...]:
        with self._lock:
            return tuple(self._conflicts.values())

    def set_session(self, session: Session | None) -> None:
        with self._condition:
            self._session = session
            self._condition.notify_all()

    def _schedule_locked(self) -> None:
        now = self._clock()
        self._local_dirty = True
        self._local_due_at = now + self._local_delay
        self._remote_due_at = now + self._remote_delay
        self._condition.notify_all()

    def save_draft(
        self,
        *,
        draft_type: str,
        title: str,
        payload: Mapping[str, Any],
        draft_id: UUID | None = None,
        active_page: str = "pos",
    ) -> DraftRecord:
        if not draft_type.strip():
            raise HotExitError("Jenis draf wajib diisi.")
        if not isinstance(payload, Mapping):
            raise HotExitError("Payload draf harus berupa objek.")

        with self._condition:
            identifier = draft_id or new_draft_id()
            existing = self._state.drafts.get(identifier)
            revision = (existing.local_revision if existing else 0) + 1
            record = DraftRecord(
                id=identifier,
                draft_type=draft_type.strip(),
                title=title,
                payload=dict(payload),
                remote_version=existing.remote_version if existing else 0,
                local_revision=revision,
                dirty=True,
                conflicted=existing.conflicted if existing else False,
                updated_at=utc_now_iso(),
            )
            self._state.drafts[identifier] = record
            self._state.workspace.active_page = active_page
            self._state.workspace.active_draft_id = identifier
            self._state.workspace.dirty = True
            self._schedule_locked()
            return record.copy()

    def update_workspace(
        self,
        *,
        active_page: str,
        tabs: list[dict[str, Any]] | None = None,
        focus_state: Mapping[str, Any] | None = None,
        cursor_state: Mapping[str, Any] | None = None,
        active_draft_id: UUID | None = None,
    ) -> WorkspaceState:
        with self._condition:
            self._state.workspace = WorkspaceState(
                active_page=active_page,
                active_draft_id=active_draft_id,
                tabs=list(tabs or []),
                focus_state=dict(focus_state or {}),
                cursor_state=dict(cursor_state or {}),
                dirty=True,
                updated_at=utc_now_iso(),
            )
            self._schedule_locked()
            return WorkspaceState.from_dict(self._state.workspace.to_dict())

    def restore(self) -> RestoreResult:
        with self._lock:
            workspace = WorkspaceState.from_dict(self._state.workspace.to_dict())
            fell_back = False
            if workspace.active_page not in KNOWN_PAGES:
                workspace.active_page = "cashier"
                workspace.active_draft_id = None
                fell_back = True
            if workspace.active_draft_id is not None:
                draft = self._state.drafts.get(workspace.active_draft_id)
                if draft is None:
                    workspace.active_page = "cashier"
                    workspace.active_draft_id = None
                    fell_back = True
            drafts = tuple(
                record.copy()
                for record in self._state.drafts.values()
                if not record.conflicted
            )
            return RestoreResult(
                active_page=workspace.active_page,
                workspace=workspace,
                drafts=drafts,
                conflicts=tuple(self._conflicts.values()),
                fell_back_to_cashier=fell_back,
            )

    def flush_local(self, *, force: bool = False) -> bool:
        with self._lock:
            if not self._local_dirty and not force:
                return False
            self._state.saved_at = utc_now_iso()
            self._storage.save(self._state.to_dict())
            self._local_dirty = False
            self._local_due_at = None
            return True

    def _context(self) -> RequestContext:
        return RequestContext(
            access_token=self._session.access_token if self._session else None,
            device_id=self._device_id,
        )

    def flush_remote(self, *, force: bool = False) -> bool:
        with self._lock:
            if self._gateway is None or self._session is None:
                return False
            now = self._clock()
            if not force and self._remote_due_at is not None and now < self._remote_due_at:
                return False
            draft_ids = [
                identifier
                for identifier, record in self._state.drafts.items()
                if record.dirty and not record.conflicted
            ]
            workspace_dirty = self._state.workspace.dirty
            if not draft_ids and not workspace_dirty:
                self._remote_due_at = None
                return False

        sent_any = False
        for identifier in draft_ids:
            with self._lock:
                record = self._state.drafts.get(identifier)
                if record is None or not record.dirty or record.conflicted:
                    continue
                snapshot = record.copy()
            try:
                response = self._gateway.rpc(
                    "save_draft",
                    {
                        "p_draft_id": str(snapshot.id),
                        "p_draft_type": snapshot.draft_type,
                        "p_title": snapshot.title,
                        "p_payload": snapshot.payload,
                        "p_expected_version": snapshot.remote_version,
                        "p_local_revision": snapshot.local_revision,
                    },
                    context=self._context(),
                )
            except SupabaseError as exc:
                self._last_sync_error = str(exc)
                with self._condition:
                    self._remote_due_at = self._clock() + 5.0
                    self._condition.notify_all()
                continue

            if not isinstance(response, Mapping):
                self._last_sync_error = "Respons save_draft tidak valid."
                continue
            status = str(response.get("status"))
            with self._condition:
                current = self._state.drafts.get(identifier)
                if current is None:
                    continue
                if status == "OK":
                    remote_draft = dict(response.get("draft") or {})
                    current.remote_version = int(remote_draft.get("version", current.remote_version))
                    current.updated_at = str(remote_draft.get("updated_at") or utc_now_iso())
                    if current.local_revision == snapshot.local_revision:
                        current.dirty = False
                    self._last_sync_error = None
                    sent_any = True
                elif status in {"CONFLICT", "ALREADY_POSTED"}:
                    remote_draft = dict(response.get("draft") or {})
                    remote_record = (
                        DraftRecord.from_remote(remote_draft)
                        if remote_draft
                        else None
                    )
                    if status == "ALREADY_POSTED" and remote_record is not None:
                        # Posting resmi sudah terjadi; draf lokal boleh dibersihkan.
                        self._state.drafts.pop(identifier, None)
                        self._conflicts.pop(identifier, None)
                    else:
                        current.conflicted = True
                        self._conflicts[identifier] = DraftConflict(
                            draft_id=identifier,
                            local=current.copy(),
                            remote=remote_record,
                            reason=str(response.get("reason") or status),
                        )
                    sent_any = True
                elif status == "DRAFT_NOT_FOUND":
                    current.conflicted = True
                    self._conflicts[identifier] = DraftConflict(
                        draft_id=identifier,
                        local=current.copy(),
                        remote=None,
                        reason="DRAFT_NOT_FOUND",
                    )
                    sent_any = True
                self._local_dirty = True
                self._local_due_at = self._clock() + self._local_delay
                self._condition.notify_all()

        if workspace_dirty:
            with self._lock:
                workspace = WorkspaceState.from_dict(self._state.workspace.to_dict())
            try:
                response = self._gateway.rpc(
                    "save_workspace_state",
                    {
                        "p_active_page": workspace.active_page,
                        "p_active_draft_id": (
                            str(workspace.active_draft_id) if workspace.active_draft_id else None
                        ),
                        "p_tabs": workspace.tabs,
                        "p_focus_state": workspace.focus_state,
                        "p_cursor_state": workspace.cursor_state,
                    },
                    context=self._context(),
                )
                if isinstance(response, Mapping) and response.get("status") == "OK":
                    with self._condition:
                        if self._state.workspace.updated_at == workspace.updated_at:
                            self._state.workspace.dirty = False
                        self._last_sync_error = None
                        self._local_dirty = True
                        self._local_due_at = self._clock() + self._local_delay
                        self._condition.notify_all()
                    sent_any = True
            except SupabaseError as exc:
                self._last_sync_error = str(exc)

        with self._condition:
            if not any(record.dirty and not record.conflicted for record in self._state.drafts.values()) and not self._state.workspace.dirty:
                self._remote_due_at = None
            elif self._remote_due_at is not None and self._remote_due_at <= self._clock():
                self._remote_due_at = self._clock() + self._remote_delay
            self._condition.notify_all()
        return sent_any

    def pull_remote(self) -> tuple[DraftConflict, ...]:
        if self._gateway is None or self._session is None:
            return ()
        try:
            remote_drafts = self._gateway.select(
                "drafts",
                query={
                    "select": "*",
                    "is_active": "eq.true",
                    "order": "updated_at.desc",
                    "limit": "200",
                },
                context=self._context(),
            )
            remote_workspaces = self._gateway.select(
                "workspace_state",
                query={"select": "*", "order": "updated_at.desc", "limit": "1"},
                context=self._context(),
            )
        except SupabaseError as exc:
            self._last_sync_error = str(exc)
            return tuple(self._conflicts.values())

        if not isinstance(remote_drafts, list):
            return tuple(self._conflicts.values())

        with self._condition:
            for raw in remote_drafts:
                if not isinstance(raw, Mapping):
                    continue
                remote = DraftRecord.from_remote(dict(raw))
                local = self._state.drafts.get(remote.id)
                if local is None:
                    self._state.drafts[remote.id] = remote
                    continue
                if local.dirty and remote.remote_version > local.remote_version:
                    local.conflicted = True
                    self._conflicts[remote.id] = DraftConflict(
                        draft_id=remote.id,
                        local=local.copy(),
                        remote=remote,
                        reason="VERSION_MISMATCH",
                    )
                elif not local.dirty and remote.remote_version >= local.remote_version:
                    self._state.drafts[remote.id] = remote

            if isinstance(remote_workspaces, list) and remote_workspaces:
                remote_workspace = WorkspaceState.from_remote(dict(remote_workspaces[0]))
                local_workspace = self._state.workspace
                if not local_workspace.dirty or (
                    remote_workspace.updated_at > local_workspace.updated_at
                    and not local_workspace.dirty
                ):
                    self._state.workspace = remote_workspace
            self._local_dirty = True
            self._local_due_at = self._clock() + self._local_delay
            self._condition.notify_all()
            return tuple(self._conflicts.values())

    def resolve_conflict(
        self,
        draft_id: UUID,
        choice: str,
        *,
        merged_payload: Mapping[str, Any] | None = None,
    ) -> DraftRecord:
        if choice not in {"local", "remote", "merge"}:
            raise HotExitError("Pilihan konflik harus local, remote, atau merge.")
        with self._condition:
            conflict = self._conflicts.get(draft_id)
            if conflict is None:
                raise HotExitError("Konflik draf tidak ditemukan.")
            current = self._state.drafts.get(draft_id)
            if current is None:
                raise HotExitError("Draf lokal tidak ditemukan.")

            if choice == "remote":
                if conflict.remote is None:
                    raise HotExitError("Versi remote tidak tersedia.")
                replacement = conflict.remote.copy()
                replacement.dirty = False
                self._state.drafts[draft_id] = replacement
                self._conflicts.pop(draft_id, None)
                self._local_dirty = True
                self._local_due_at = self._clock() + self._local_delay
                self._condition.notify_all()
                return replacement.copy()

            if choice == "merge":
                if merged_payload is None:
                    raise HotExitError("Payload hasil merge wajib diberikan.")
                current.payload = dict(merged_payload)
            current.remote_version = (
                conflict.remote.remote_version if conflict.remote is not None else 0
            )
            current.local_revision += 1
            current.dirty = True
            current.conflicted = False
            current.updated_at = utc_now_iso()
            self._conflicts.pop(draft_id, None)
            self._schedule_locked()
            return current.copy()

    def confirm_official_save(self, draft_id: UUID) -> None:
        """Hapus draf hanya setelah server mengonfirmasi posting resmi."""

        if self._gateway is None or self._session is None:
            raise HotExitError("Konfirmasi posting membutuhkan koneksi server.")
        try:
            response = self._gateway.rpc(
                "delete_draft_after_post",
                {"p_draft_id": str(draft_id)},
                context=self._context(),
            )
        except SupabaseError as exc:
            raise HotExitError("Konfirmasi posting belum dapat diverifikasi.") from exc
        if not isinstance(response, Mapping) or response.get("status") != "OK":
            raise DraftNotPosted("Server belum mengonfirmasi posting resmi; draf tetap disimpan.")
        with self._condition:
            self._state.drafts.pop(draft_id, None)
            self._conflicts.pop(draft_id, None)
            if self._state.workspace.active_draft_id == draft_id:
                self._state.workspace.active_draft_id = None
            self._local_dirty = True
            self._local_due_at = self._clock() + self._local_delay
            self._condition.notify_all()

    def discard_draft(self, draft_id: UUID, reason: str = "") -> None:
        if self._gateway is not None and self._session is not None:
            try:
                self._gateway.rpc(
                    "discard_draft",
                    {"p_draft_id": str(draft_id), "p_reason": reason},
                    context=self._context(),
                )
            except SupabaseError as exc:
                raise HotExitError("Draf belum dapat dibatalkan di server.") from exc
        with self._condition:
            self._state.drafts.pop(draft_id, None)
            self._conflicts.pop(draft_id, None)
            if self._state.workspace.active_draft_id == draft_id:
                self._state.workspace.active_draft_id = None
            self._schedule_locked()

    def _run(self) -> None:
        while True:
            with self._condition:
                if self._stop:
                    return
                now = self._clock()
                due_candidates = [
                    value
                    for value in (self._local_due_at, self._remote_due_at)
                    if value is not None
                ]
                if not due_candidates:
                    self._condition.wait(timeout=60)
                    continue
                due = min(due_candidates)
                if due > now:
                    self._condition.wait(timeout=due - now)
                    continue
                do_local = self._local_due_at is not None and self._local_due_at <= now
                do_remote = self._remote_due_at is not None and self._remote_due_at <= now

            if do_local:
                try:
                    self.flush_local()
                except Exception as exc:  # worker tidak boleh mati diam-diam
                    self._last_sync_error = f"Buffer lokal: {exc}"
                    with self._condition:
                        self._local_due_at = self._clock() + 1.0
            if do_remote:
                try:
                    self.flush_remote()
                except Exception as exc:
                    self._last_sync_error = f"Sinkronisasi draf: {exc}"
                    with self._condition:
                        self._remote_due_at = self._clock() + 5.0

    def close(self, *, flush: bool = True) -> None:
        with self._condition:
            self._stop = True
            self._condition.notify_all()
        if self._worker is not None:
            self._worker.join(timeout=2)
            self._worker = None
        if flush:
            self.flush_local(force=self._local_dirty)
            self.flush_remote(force=True)
