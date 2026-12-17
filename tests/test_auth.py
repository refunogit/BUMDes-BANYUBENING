from __future__ import annotations

import base64
import hashlib
from typing import Any
from urllib.request import urlopen
from uuid import UUID

import pytest

from app.auth.models import AuthStatus, Session
from app.auth.oauth import LoopbackOAuthServer, create_pkce_pair
from app.auth.service import AuthError, AuthService, LoginThrottled, LogoutBlocked
from app.config import Settings
from app.security.credential_store import InMemoryCredentialStore
from app.security.passwords import validate_password
from app.supabase_client import SupabaseError


USER_ID = UUID("10000000-0000-4000-8000-000000000001")
DEVICE_ID = UUID("30000000-0000-4000-8000-000000000001")
OTHER_DEVICE = UUID("30000000-0000-4000-8000-000000000002")


def settings() -> Settings:
    return Settings(
        environment="test",
        supabase_url="https://supabase.example.test",
        supabase_anon_key="anon-test",
    )


def auth_payload(*, expires_in: int = 3600) -> dict[str, Any]:
    return {
        "access_token": "access-token",
        "refresh_token": "refresh-token",
        "expires_in": expires_in,
        "user": {
            "id": str(USER_ID),
            "email": "kasir@example.test",
            "user_metadata": {"store_name": "BUMDes Banyu Bening", "display_name": "Kasir Utama"},
        },
    }


def device_dict(device_id: UUID = DEVICE_ID, *, current: bool = True) -> dict[str, Any]:
    return {
        "id": str(device_id),
        "computer_name": "KASIR-PC",
        "device_label": "Kasir",
        "last_seen_at": "2026-12-17T00:00:00Z",
        "is_current": current,
    }


class FakeGateway:
    def __init__(self, *, rpc_results: dict[str, Any] | None = None, password_error: bool = False) -> None:
        self.rpc_results = rpc_results or {}
        self.password_error = password_error
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.logout_called = False

    def rpc(self, name: str, payload=None, *, context=None):
        payload = dict(payload or {})
        self.calls.append((name, payload))
        result = self.rpc_results.get(name)
        if isinstance(result, Exception):
            raise result
        if callable(result):
            return result(payload)
        return result if result is not None else {"status": "OK"}

    def auth_password(self, email: str, password: str):
        self.calls.append(("auth_password", {"email": email, "password": password}))
        if self.password_error:
            raise SupabaseError("HTTP 400", status_code=400)
        return auth_payload()

    def auth_refresh(self, refresh_token: str):
        self.calls.append(("auth_refresh", {"refresh_token": refresh_token}))
        return auth_payload()

    def auth_logout(self, access_token: str, *, scope: str = "local"):
        self.logout_called = True
        return {}

    def auth_signup(self, email: str, password: str, *, metadata, email_redirect_to=None):
        self.calls.append(("auth_signup", {"email": email, "metadata": dict(metadata)}))
        return {"user": {"id": str(USER_ID), "email": email, "user_metadata": metadata}}


def default_rpc_results() -> dict[str, Any]:
    return {
        "check_login_allowed": {"allowed": True, "retry_after_seconds": 0},
        "record_login_failure": {"retry_after_seconds": 30},
        "record_login_success": {"status": "OK"},
        "bootstrap_store": {"status": "EXISTS", "store_id": "20000000-0000-4000-8000-000000000001"},
        "register_device": {"status": "OK", "device_id": str(DEVICE_ID), "devices": [device_dict()]},
        "touch_my_device": {"status": "OK"},
        "list_my_devices": {"status": "OK", "devices": [device_dict()]},
        "revoke_my_device": {"status": "REVOKED", "devices": []},
    }


def make_service(
    gateway: FakeGateway,
    store: InMemoryCredentialStore,
    *,
    draft_flush=None,
) -> AuthService:
    return AuthService(
        settings(),
        store,
        gateway=gateway,  # type: ignore[arg-type]
        computer_name="KASIR-PC",
        clock=lambda: 1_000.0,
        draft_flush=draft_flush,
    )


def test_password_policy_requires_length_uppercase_and_digit() -> None:
    assert validate_password("Pendek1").valid is False
    assert validate_password("semua kecil 123").valid is False
    assert validate_password("TanpaAngkaABC").valid is False
    assert validate_password("BenarSekali1", "BenarSekali1").valid is True
    assert validate_password("BenarSekali1", "Berbeda1").valid is False


def test_in_memory_credentials_are_stable_for_device_and_session() -> None:
    store = InMemoryCredentialStore()

    first = store.get_or_create_device_id()
    second = store.get_or_create_device_id()

    assert first == second
    assert store.load_session() is None


def test_pkce_s256_challenge_is_correct() -> None:
    pair = create_pkce_pair()
    expected = base64.urlsafe_b64encode(
        hashlib.sha256(pair.verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")

    assert pair.method == "S256"
    assert pair.challenge == expected
    assert len(pair.verifier) >= 43


def test_loopback_receives_callback_and_closes() -> None:
    with LoopbackOAuthServer(timeout_seconds=2) as receiver:
        with urlopen(f"{receiver.redirect_uri}?code=auth-code&state=state-123", timeout=2) as response:
            assert response.status == 200
        callback = receiver.wait()
        assert callback.code == "auth-code"
        assert callback.state == "state-123"

    with pytest.raises(OSError):
        urlopen(f"http://127.0.0.1:{receiver.port}/callback", timeout=0.2)


def test_login_success_persists_session_in_credential_store() -> None:
    gateway = FakeGateway(rpc_results=default_rpc_results())
    store = InMemoryCredentialStore()
    store._set("device", str(DEVICE_ID))
    service = make_service(gateway, store)

    result = service.sign_in_password("KASIR@example.test", "BenarSekali1")

    assert result.status is AuthStatus.AUTHENTICATED
    assert result.session is not None
    assert store.load_session() == result.session
    assert store.get_or_create_device_id() == DEVICE_ID
    assert any(call[0] == "record_login_success" for call in gateway.calls)


def test_device_limit_keeps_pending_session_until_slot_is_freed() -> None:
    results = default_rpc_results()
    results["register_device"] = {
        "status": "DEVICE_LIMIT",
        "devices": [device_dict(), device_dict(OTHER_DEVICE, current=False)],
    }
    gateway = FakeGateway(rpc_results=results)
    store = InMemoryCredentialStore()
    service = make_service(gateway, store)

    result = service.sign_in_password("kasir@example.test", "BenarSekali1")

    assert result.status is AuthStatus.DEVICE_LIMIT
    assert len(result.devices) == 2
    assert store.load_session() is None
    assert service.list_devices()[0].computer_name == "KASIR-PC"

    gateway.rpc_results["register_device"] = {
        "status": "OK",
        "device_id": str(DEVICE_ID),
        "devices": [device_dict()],
    }
    retry = service.retry_device_registration()

    assert retry.status is AuthStatus.AUTHENTICATED
    assert store.load_session() == retry.session


def test_throttled_login_does_not_call_password_auth() -> None:
    results = default_rpc_results()
    results["check_login_allowed"] = {"allowed": False, "retry_after_seconds": 45}
    gateway = FakeGateway(rpc_results=results)
    service = make_service(gateway, InMemoryCredentialStore())

    with pytest.raises(LoginThrottled) as error:
        service.sign_in_password("kasir@example.test", "BenarSekali1")

    assert error.value.retry_after_seconds == 45
    assert not any(call[0] == "auth_password" for call in gateway.calls)


def test_invalid_login_uses_neutral_error_and_records_failure() -> None:
    gateway = FakeGateway(rpc_results=default_rpc_results(), password_error=True)
    service = make_service(gateway, InMemoryCredentialStore())

    with pytest.raises(AuthError) as error:
        service.sign_in_password("kasir@example.test", "SalahSekali1")

    assert "Email atau password salah" in str(error.value)
    assert "terdaftar" not in str(error.value).lower()
    assert any(call[0] == "record_login_failure" for call in gateway.calls)


def test_sign_up_requires_strong_password_and_confirmation() -> None:
    gateway = FakeGateway(rpc_results=default_rpc_results())
    service = make_service(gateway, InMemoryCredentialStore())

    with pytest.raises(AuthError, match="minimal 10"):
        service.sign_up_email(
            store_name="BUMDes Banyu Bening",
            display_name="Kasir",
            email="kasir@example.test",
            password="lemah",
            confirmation="lemah",
        )
    assert not gateway.calls


def test_email_signup_without_session_waits_for_verification() -> None:
    gateway = FakeGateway(rpc_results=default_rpc_results())
    service = make_service(gateway, InMemoryCredentialStore())

    result = service.sign_up_email(
        store_name="BUMDes Banyu Bening",
        display_name="Kasir",
        email="kasir@example.test",
        password="BenarSekali1",
        confirmation="BenarSekali1",
    )

    assert result.status is AuthStatus.EMAIL_VERIFICATION_REQUIRED
    assert result.session is None


def test_resume_refreshes_expired_session_and_touches_device() -> None:
    gateway = FakeGateway(rpc_results=default_rpc_results())
    store = InMemoryCredentialStore()
    expired = Session(
        access_token="old-access",
        refresh_token="refresh-token",
        expires_at=900,
        user_id=USER_ID,
        email="kasir@example.test",
    )
    store.save_session(expired)
    store._set("device", str(DEVICE_ID))
    service = make_service(gateway, store)

    result = service.resume_session()

    assert result is not None
    assert result.status is AuthStatus.AUTHENTICATED
    assert result.session is not None
    assert result.session.access_token == "access-token"
    assert store.load_session() == result.session
    assert any(call[0] == "touch_my_device" for call in gateway.calls)


def test_logout_flushes_draft_and_clears_only_local_session() -> None:
    gateway = FakeGateway(rpc_results=default_rpc_results())
    store = InMemoryCredentialStore()
    store._set("device", str(DEVICE_ID))
    service = make_service(gateway, store)
    service.sign_in_password("kasir@example.test", "BenarSekali1")

    message = service.logout()

    assert "perangkat ini" in message
    assert gateway.logout_called is True
    assert store.load_session() is None
    assert store.get_or_create_device_id() == DEVICE_ID


def test_logout_requires_confirmation_when_draft_only_local() -> None:
    gateway = FakeGateway(rpc_results=default_rpc_results())
    store = InMemoryCredentialStore()
    service = make_service(gateway, store, draft_flush=lambda: False)
    service.sign_in_password("kasir@example.test", "BenarSekali1")

    with pytest.raises(LogoutBlocked):
        service.logout()
    assert store.load_session() is not None

    service.logout(confirm_offline_local_draft=True)
    assert store.load_session() is None
