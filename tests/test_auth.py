from __future__ import annotations

import base64
import hashlib
from typing import Any
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen
from uuid import UUID

import pytest

from app.auth.models import AuthStatus, Session
from app.auth.oauth import GoogleOAuthFlow, LoopbackOAuthServer, create_pkce_pair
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

    def auth_pkce(self, auth_code: str, code_verifier: str):
        self.calls.append(
            ("auth_pkce", {"auth_code": auth_code, "code_verifier": code_verifier})
        )
        return auth_payload()

    def auth_logout(self, access_token: str, *, scope: str = "local"):
        self.logout_called = True
        return {}

    def auth_signup(self, email: str, password: str, *, metadata, email_redirect_to=None):
        self.calls.append(("auth_signup", {"email": email, "metadata": dict(metadata)}))
        return {"user": {"id": str(USER_ID), "email": email, "user_metadata": metadata}}

    def functions_invoke(self, name, payload=None, *, context=None):
        payload = dict(payload or {})
        self.calls.append((f"function:{name}", payload))
        configured = self.rpc_results.get("mfa-otp")
        if isinstance(configured, Exception):
            raise configured
        if callable(configured):
            return configured(payload)
        if configured is not None:
            return configured
        if payload.get("action") == "send":
            return {
                "status": "OK",
                "challenge_id": "60000000-0000-4000-8000-000000000001",
                "channel": payload.get("channel", "email"),
                "destination_hint": "ka***@gmail.com",
                "expires_at": "2026-12-17T00:05:00Z",
                "resend_after_seconds": 60,
            }
        return {
            "status": "OK",
            "trusted": True,
            "devices": [device_dict()],
        }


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


def test_loopback_rejects_wrong_state_and_host() -> None:
    with LoopbackOAuthServer(timeout_seconds=0.2, expected_state="state-benar") as receiver:
        with pytest.raises(HTTPError) as wrong_state:
            urlopen(
                f"{receiver.redirect_uri}?code=auth-code&state=state-salah",
                timeout=2,
            )
        assert wrong_state.value.code == 400

        request = Request(
            f"{receiver.redirect_uri}?code=auth-code&state=state-benar",
            headers={"Host": "evil.example"},
        )
        with pytest.raises(HTTPError) as wrong_host:
            urlopen(request, timeout=2)
        assert wrong_host.value.code == 404

        with pytest.raises(TimeoutError):
            receiver.wait()


def test_google_authorization_url_carries_state_in_redirect_to() -> None:
    flow = GoogleOAuthFlow(settings())

    url = flow.authorization_url(
        redirect_uri="http://127.0.0.1:45678/callback",
        state="state-acak",
        challenge="challenge-s256",
    )
    query = parse_qs(urlparse(url).query)

    assert query["provider"] == ["google"]
    assert query["code_challenge_method"] == ["s256"]
    assert query["redirect_to"] == [
        "http://127.0.0.1:45678/callback?state=state-acak"
    ]
    assert "state" not in query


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
    assert service.pending_result is not None
    assert service.pending_result.status is AuthStatus.DEVICE_LIMIT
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


def test_new_device_requires_otp_before_session_is_saved() -> None:
    results = default_rpc_results()
    results["register_device"] = {
        "status": "OTP_REQUIRED",
        "device_id": str(DEVICE_ID),
        "devices": [],
    }
    gateway = FakeGateway(rpc_results=results)
    store = InMemoryCredentialStore()
    store.save_session(
        Session(
            access_token="sesi-lama",
            refresh_token="refresh-lama",
            expires_at=9_999,
            user_id=USER_ID,
            email="kasir@example.test",
        )
    )
    service = make_service(gateway, store)

    pending = service.sign_in_password("kasir@example.test", "BenarSekali1")

    assert pending.status is AuthStatus.PENDING_VERIFICATION
    assert pending.pending_verification is True
    assert store.load_session() is None

    challenge = service.request_mfa_otp("email")
    assert challenge["status"] == "OK"
    assert challenge["resend_after_seconds"] == 60
    assert challenge["destination_hint"] == "ka***@gmail.com"

    verified = service.verify_mfa_otp("123456")
    assert verified.status is AuthStatus.AUTHENTICATED
    assert store.load_session() == verified.session
    assert any(call[0] == "function:mfa-otp" for call in gateway.calls)


def test_wrong_otp_keeps_session_pending() -> None:
    results = default_rpc_results()
    results["register_device"] = {"status": "OTP_REQUIRED", "devices": []}
    results["mfa-otp"] = lambda payload: (
        {
            "status": "OK",
            "challenge_id": "60000000-0000-4000-8000-000000000001",
            "destination_hint": "ka***@gmail.com",
            "expires_at": "2026-12-17T00:05:00Z",
            "resend_after_seconds": 60,
        }
        if payload.get("action") == "send"
        else {"status": "INVALID_CODE", "attempts_remaining": 2}
    )
    gateway = FakeGateway(rpc_results=results)
    store = InMemoryCredentialStore()
    service = make_service(gateway, store)

    service.sign_in_password("kasir@example.test", "BenarSekali1")
    service.request_mfa_otp()
    result = service.verify_mfa_otp("000000")

    assert result.status is AuthStatus.PENDING_VERIFICATION
    assert "Sisa percobaan: 2" in result.message
    assert store.load_session() is None


def test_manual_logout_forces_otp_on_next_login() -> None:
    results = default_rpc_results()
    gateway = FakeGateway(rpc_results=results)
    store = InMemoryCredentialStore()
    store._set("device", str(DEVICE_ID))
    service = make_service(gateway, store)

    first = service.sign_in_password("kasir@example.test", "BenarSekali1")
    assert first.status is AuthStatus.AUTHENTICATED
    service.logout()

    results["register_device"] = {"status": "OTP_REQUIRED", "devices": []}
    second = service.sign_in_password("kasir@example.test", "BenarSekali1")

    assert second.status is AuthStatus.PENDING_VERIFICATION
    assert store.load_session() is None
    assert any(call[0] == "mark_device_logged_out" for call in gateway.calls)
    assert store.is_otp_required(DEVICE_ID) is True


def test_resume_with_untrusted_device_clears_saved_session() -> None:
    results = default_rpc_results()
    results["touch_my_device"] = {"status": "OTP_REQUIRED", "device_id": str(DEVICE_ID)}
    gateway = FakeGateway(rpc_results=results)
    store = InMemoryCredentialStore()
    store._set("device", str(DEVICE_ID))
    store.save_session(
        Session(
            access_token="access-token",
            refresh_token="refresh-token",
            expires_at=9_999,
            user_id=USER_ID,
            email="kasir@example.test",
        )
    )
    service = make_service(gateway, store)

    result = service.resume_session()

    assert result is not None
    assert result.status is AuthStatus.PENDING_VERIFICATION
    assert store.load_session() is None
    assert store.is_otp_required(DEVICE_ID) is True
    assert service.pending_result is not None


def test_wrong_otp_can_be_retried_with_the_same_challenge() -> None:
    results = default_rpc_results()
    results["register_device"] = {"status": "OTP_REQUIRED", "devices": []}
    results["mfa-otp"] = lambda payload: (
        {
            "status": "OK",
            "challenge_id": "60000000-0000-4000-8000-000000000001",
            "destination_hint": "ka***@gmail.com",
            "expires_at": "2026-12-17T00:05:00Z",
            "resend_after_seconds": 60,
        }
        if payload.get("action") == "send"
        else {"status": "INVALID_CODE", "attempts_remaining": 1}
    )
    gateway = FakeGateway(rpc_results=results)
    service = make_service(gateway, InMemoryCredentialStore())
    service.sign_in_password("kasir@example.test", "BenarSekali1")
    service.request_mfa_otp()
    first = service.verify_mfa_otp("000000")

    second = service.verify_mfa_otp("111111")

    verify_calls = [
        payload for name, payload in gateway.calls
        if name == "function:mfa-otp" and payload.get("action") == "verify"
    ]
    assert first.status is AuthStatus.PENDING_VERIFICATION
    assert second.status is AuthStatus.PENDING_VERIFICATION
    assert len(verify_calls) == 2
    assert all(
        payload["challenge_id"] == "60000000-0000-4000-8000-000000000001"
        for payload in verify_calls
    )


def test_failed_or_cooldown_send_does_not_resurrect_old_challenge() -> None:
    results = default_rpc_results()
    results["register_device"] = {"status": "OTP_REQUIRED", "devices": []}
    send_count = {"value": 0}

    def otp_response(payload):
        if payload.get("action") == "send":
            send_count["value"] += 1
            if send_count["value"] == 1:
                return {
                    "status": "OK",
                    "challenge_id": "60000000-0000-4000-8000-000000000001",
                    "destination_hint": "ka***@gmail.com",
                    "expires_at": "2026-12-17T00:05:00Z",
                    "resend_after_seconds": 60,
                }
            return {"status": "DELIVERY_FAILED"}
        return {"status": "OK", "devices": [device_dict()]}

    results["mfa-otp"] = otp_response
    gateway = FakeGateway(rpc_results=results)
    service = make_service(gateway, InMemoryCredentialStore())
    service.sign_in_password("kasir@example.test", "BenarSekali1")

    first = service.request_mfa_otp("email")
    assert first["challenge_id"] == "60000000-0000-4000-8000-000000000001"

    failed = service.request_mfa_otp("email")
    assert failed["status"] == "DELIVERY_FAILED"
    assert service._pending_challenge_id is None

    results["mfa-otp"] = lambda payload: {
        "status": "RESEND_COOLDOWN",
        "retry_after_seconds": 42,
        "resend_after_seconds": 42,
        "challenge_active": False,
    }
    cooldown = service.request_mfa_otp("email")
    assert "42" in cooldown["message"]
    assert service._pending_challenge_id is None


def test_cancel_mfa_clears_pending_and_marks_otp_required() -> None:
    results = default_rpc_results()
    results["register_device"] = {"status": "OTP_REQUIRED", "devices": []}
    gateway = FakeGateway(rpc_results=results)
    store = InMemoryCredentialStore()
    store._set("device", str(DEVICE_ID))
    service = make_service(gateway, store)

    pending = service.sign_in_password("kasir@example.test", "BenarSekali1")
    assert pending.status is AuthStatus.PENDING_VERIFICATION

    message = service.cancel_mfa_verification()

    assert "pilih akun" in message.lower()
    assert service.pending_result is None
    assert store.load_session() is None
    assert store.is_otp_required(DEVICE_ID) is True
    assert gateway.logout_called is True


def test_start_google_oauth_completes_pkce_and_registers_device() -> None:
    gateway = FakeGateway(rpc_results=default_rpc_results())
    store = InMemoryCredentialStore()
    store._set("device", str(DEVICE_ID))

    def browser_open(url: str) -> bool:
        query = parse_qs(urlparse(url).query)
        redirect_to = query["redirect_to"][0]
        with urlopen(f"{redirect_to}&code=kode-google", timeout=2) as response:
            assert response.status == 200
        return True

    service = AuthService(
        settings(),
        store,
        gateway=gateway,  # type: ignore[arg-type]
        computer_name="KASIR-PC",
        clock=lambda: 1_000.0,
        browser_open=browser_open,
    )

    result = service.start_google_oauth()

    assert result.status is AuthStatus.AUTHENTICATED
    pkce_calls = [call for call in gateway.calls if call[0] == "auth_pkce"]
    assert len(pkce_calls) == 1
    assert pkce_calls[0][1]["auth_code"] == "kode-google"
    assert len(pkce_calls[0][1]["code_verifier"]) >= 43
    assert store.load_session() is not None


def test_google_oauth_uses_os_browser_by_default(monkeypatch) -> None:
    gateway = FakeGateway(rpc_results=default_rpc_results())
    store = InMemoryCredentialStore()
    store._set("device", str(DEVICE_ID))

    def browser_open(url: str) -> bool:
        redirect_to = parse_qs(urlparse(url).query)["redirect_to"][0]
        with urlopen(f"{redirect_to}&code=kode-browser-os", timeout=2) as response:
            assert response.status == 200
        return True

    monkeypatch.setattr("app.auth.service.webbrowser.open", browser_open)
    service = AuthService(
        settings(),
        store,
        gateway=gateway,  # type: ignore[arg-type]
        computer_name="KASIR-PC",
        clock=lambda: 1_000.0,
    )

    result = service.start_google_oauth()

    assert result.status is AuthStatus.AUTHENTICATED
    assert any(
        call[0] == "auth_pkce" and call[1]["auth_code"] == "kode-browser-os"
        for call in gateway.calls
    )


def test_terminal_otp_failure_cannot_reuse_invalidated_challenge() -> None:
    results = default_rpc_results()
    results["register_device"] = {"status": "OTP_REQUIRED", "devices": []}
    results["mfa-otp"] = lambda payload: (
        {
            "status": "OK",
            "challenge_id": "60000000-0000-4000-8000-000000000001",
            "destination_hint": "ka***@gmail.com",
            "expires_at": "2026-12-17T00:05:00Z",
            "resend_after_seconds": 60,
        }
        if payload.get("action") == "send"
        else {"status": "TOO_MANY_ATTEMPTS", "attempts_remaining": 0}
    )
    gateway = FakeGateway(rpc_results=results)
    service = make_service(gateway, InMemoryCredentialStore())
    service.sign_in_password("kasir@example.test", "BenarSekali1")
    service.request_mfa_otp()

    result = service.verify_mfa_otp("000000")

    assert result.status is AuthStatus.PENDING_VERIFICATION
    assert result.otp_status == "TOO_MANY_ATTEMPTS"
    assert service._pending_challenge_id is None
    with pytest.raises(AuthError, match="Minta kode OTP"):
        service.verify_mfa_otp("000000")
