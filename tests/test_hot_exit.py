from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest

from app.auth.models import Session
from app.hot_exit.models import DraftRecord, HotExitState, WorkspaceState
from app.hot_exit.service import DraftNotPosted, HotExitService
from app.hot_exit.storage import EncryptedHotExitStore, HotExitCorruptError
from app.security.credential_store import InMemoryCredentialStore


USER_ID = UUID("10000000-0000-4000-8000-000000000001")
DEVICE_ID = UUID("30000000-0000-4000-8000-000000000001")
DRAFT_ID = UUID("50000000-0000-4000-8000-000000000001")


def session() -> Session:
    return Session(
        access_token="access-token",
        refresh_token="refresh-token",
        expires_at=10_000,
        user_id=USER_ID,
        email="kasir@example.test",
    )


class FakeHotExitGateway:
    def __init__(self) -> None:
        self.rpc_results: dict[str, Any] = {}
        self.select_results: dict[str, Any] = {"drafts": [], "workspace_state": []}
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def rpc(self, name: str, payload=None, *, context=None):
        payload = dict(payload or {})
        self.calls.append((name, payload))
        result = self.rpc_results.get(name)
        if callable(result):
            return result(payload)
        if result is not None:
            return result
        if name == "save_draft":
            version = int(payload["p_expected_version"]) + 1
            return {
                "status": "OK",
                "draft": {
                    "id": payload["p_draft_id"],
                    "draft_type": payload["p_draft_type"],
                    "title": payload["p_title"],
                    "payload": payload["p_payload"],
                    "version": version,
                    "updated_at": "2026-12-17T00:00:00Z",
                },
            }
        if name == "save_workspace_state":
            return {"status": "OK"}
        if name == "delete_draft_after_post":
            return {"status": "OK"}
        if name == "discard_draft":
            return {"status": "OK"}
        return {"status": "OK"}

    def select(self, table: str, *, query=None, context=None):
        self.calls.append((f"select:{table}", dict(query or {})))
        return self.select_results.get(table, [])


def make_service(
    tmp_path: Path,
    gateway: FakeHotExitGateway | None = None,
    *,
    key: bytes | None = None,
) -> HotExitService:
    storage = EncryptedHotExitStore(tmp_path / "hot-exit.bin", key or b"k" * 32)
    return HotExitService(
        storage,
        gateway=gateway or FakeHotExitGateway(),
        session=session(),
        device_id=DEVICE_ID,
        auto_start=False,
        clock=lambda: 100.0,
    )


def test_encrypted_hot_exit_store_roundtrip_and_no_plaintext(tmp_path: Path) -> None:
    path = tmp_path / "hot-exit.bin"
    store = EncryptedHotExitStore(path, b"a" * 32)
    state = HotExitState(
        workspace=WorkspaceState(active_page="pos", focus_state={"field": "qty"}),
        drafts={
            DRAFT_ID: DraftRecord(
                id=DRAFT_ID,
                draft_type="SALE",
                title="Draf rahasia",
                payload={"customer": "Pelanggan Rahasia", "qty": 0},
            )
        },
    )

    store.save(state.to_dict())
    loaded = store.load()

    assert "Pelanggan Rahasia" not in path.read_text(errors="ignore")
    assert loaded["drafts"][str(DRAFT_ID)]["payload"]["customer"] == "Pelanggan Rahasia"
    assert loaded["workspace"]["focus_state"] == {"field": "qty"}


def test_encrypted_store_rejects_wrong_key(tmp_path: Path) -> None:
    path = tmp_path / "hot-exit.bin"
    EncryptedHotExitStore(path, b"a" * 32).save({"secret": "nilai"})

    with pytest.raises(HotExitCorruptError):
        EncryptedHotExitStore(path, b"b" * 32).load()


def test_credential_store_creates_stable_256_bit_buffer_key() -> None:
    store = InMemoryCredentialStore()

    first = store.get_or_create_buffer_key()
    second = store.get_or_create_buffer_key()

    assert len(first) == 32
    assert first == second


def test_save_draft_uses_10ms_local_and_1_25s_remote_debounce(tmp_path: Path) -> None:
    service = make_service(tmp_path)

    record = service.save_draft(
        draft_type="SALE",
        title="Transaksi",
        payload={"qty": 0, "price": None},
        draft_id=DRAFT_ID,
    )

    assert record.local_revision == 1
    assert service.local_due_at == pytest.approx(100.01)
    assert service.remote_due_at == pytest.approx(101.25)
    restore = service.restore()
    assert restore.active_page == "pos"
    assert restore.workspace.active_draft_id == DRAFT_ID
    assert restore.drafts[0].payload == {"qty": 0, "price": None}


def test_flush_local_restores_after_power_loss(tmp_path: Path) -> None:
    service = make_service(tmp_path)
    service.save_draft(
        draft_type="SALE",
        title="Transaksi",
        payload={"items": [{"qty": 0}]},
        draft_id=DRAFT_ID,
        active_page="pos",
    )
    service.update_workspace(
        active_page="pos",
        tabs=[{"id": "pos", "title": "Kasir"}],
        focus_state={"field": "qty"},
        cursor_state={"start": 0, "end": 0},
        active_draft_id=DRAFT_ID,
    )
    service.flush_local(force=True)

    recovered = make_service(tmp_path)
    restored = recovered.restore()

    assert restored.active_page == "pos"
    assert restored.workspace.focus_state == {"field": "qty"}
    assert restored.workspace.cursor_state == {"start": 0, "end": 0}
    assert restored.workspace.tabs == [{"id": "pos", "title": "Kasir"}]
    assert restored.drafts[0].payload == {"items": [{"qty": 0}]}


def test_remote_sync_increments_version_and_clears_dirty(tmp_path: Path) -> None:
    gateway = FakeHotExitGateway()
    service = make_service(tmp_path, gateway)
    service.save_draft(
        draft_type="SALE",
        title="Transaksi",
        payload={"qty": 1},
        draft_id=DRAFT_ID,
    )

    assert service.flush_remote(force=True) is True
    restored = service.restore()

    assert restored.drafts[0].remote_version == 1
    assert restored.drafts[0].dirty is False
    assert any(call[0] == "save_workspace_state" for call in gateway.calls)


def test_version_conflict_never_overwrites_and_can_be_merged(tmp_path: Path) -> None:
    gateway = FakeHotExitGateway()
    service = make_service(tmp_path, gateway)
    service.save_draft(
        draft_type="SALE",
        title="Lokal",
        payload={"value": "lokal"},
        draft_id=DRAFT_ID,
    )
    service.flush_remote(force=True)
    service.save_draft(
        draft_type="SALE",
        title="Lokal",
        payload={"value": "lokal-baru"},
        draft_id=DRAFT_ID,
    )

    gateway.rpc_results["save_draft"] = {
        "status": "CONFLICT",
        "reason": "VERSION_MISMATCH",
        "draft": {
            "id": str(DRAFT_ID),
            "draft_type": "SALE",
            "title": "Remote",
            "payload": {"value": "remote"},
            "version": 5,
            "updated_at": "2026-12-17T00:00:00Z",
        },
    }
    service.flush_remote(force=True)

    conflicts = service.conflicts
    assert len(conflicts) == 1
    assert conflicts[0].local.payload == {"value": "lokal-baru"}
    assert conflicts[0].remote is not None
    assert conflicts[0].remote.payload == {"value": "remote"}

    gateway.rpc_results["save_draft"] = lambda payload: {
        "status": "OK",
        "draft": {
            "id": payload["p_draft_id"],
            "draft_type": payload["p_draft_type"],
            "title": payload["p_title"],
            "payload": payload["p_payload"],
            "version": 6,
            "updated_at": "2026-12-17T00:00:01Z",
        },
    }
    merged = service.resolve_conflict(
        DRAFT_ID,
        "merge",
        merged_payload={"value": "gabungan"},
    )
    assert merged.payload == {"value": "gabungan"}
    assert merged.remote_version == 5

    service.flush_remote(force=True)
    restored = service.restore().drafts[0]
    assert restored.payload == {"value": "gabungan"}
    assert restored.remote_version == 6
    assert restored.dirty is False
    assert service.conflicts == ()


def test_remote_newer_version_creates_conflict_without_overwrite(tmp_path: Path) -> None:
    gateway = FakeHotExitGateway()
    service = make_service(tmp_path, gateway)
    service.save_draft(
        draft_type="SALE",
        title="Lokal",
        payload={"value": "lokal"},
        draft_id=DRAFT_ID,
    )
    service.flush_remote(force=True)
    service.save_draft(
        draft_type="SALE",
        title="Lokal",
        payload={"value": "lokal-offline"},
        draft_id=DRAFT_ID,
    )
    gateway.select_results["drafts"] = [
        {
            "id": str(DRAFT_ID),
            "draft_type": "SALE",
            "title": "Remote",
            "payload": {"value": "remote-baru"},
            "version": 2,
            "updated_at": "2026-12-17T00:00:00Z",
        }
    ]

    conflicts = service.pull_remote()

    assert len(conflicts) == 1
    assert conflicts[0].local.payload == {"value": "lokal-offline"}
    assert conflicts[0].remote is not None
    assert conflicts[0].remote.payload == {"value": "remote-baru"}


def test_draft_delete_requires_server_post_confirmation(tmp_path: Path) -> None:
    gateway = FakeHotExitGateway()
    service = make_service(tmp_path, gateway)
    service.save_draft(
        draft_type="SALE",
        title="Transaksi",
        payload={"total": 1000},
        draft_id=DRAFT_ID,
    )
    gateway.rpc_results["delete_draft_after_post"] = {"status": "POST_REQUIRED"}

    with pytest.raises(DraftNotPosted):
        service.confirm_official_save(DRAFT_ID)
    assert service.restore().drafts

    gateway.rpc_results["delete_draft_after_post"] = {"status": "OK"}
    service.confirm_official_save(DRAFT_ID)
    assert service.restore().drafts == ()


def test_unknown_page_falls_back_to_cashier(tmp_path: Path) -> None:
    service = make_service(tmp_path)
    service.update_workspace(active_page="halaman-tidak-dikenal")

    restored = service.restore()

    assert restored.active_page == "cashier"
    assert restored.fell_back_to_cashier is True


def test_missing_processed_draft_falls_back_to_cashier(tmp_path: Path) -> None:
    service = make_service(tmp_path)
    service.update_workspace(active_page="pos", active_draft_id=uuid4())

    restored = service.restore()

    assert restored.active_page == "cashier"
    assert restored.workspace.active_draft_id is None
    assert restored.fell_back_to_cashier is True
