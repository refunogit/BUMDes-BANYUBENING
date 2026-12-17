"""Layanan autentikasi, sesi perangkat, dan registrasi tiga slot."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import platform
import secrets
import time
import webbrowser
from typing import Any
from uuid import UUID

from app.auth.models import AuthResult, AuthStatus, DeviceInfo, DeviceRegistration, Session
from app.auth.oauth import GoogleOAuthFlow, LoopbackOAuthServer, create_pkce_pair
from app.config import Settings
from app.security.credential_store import CredentialStore, CredentialStoreError
from app.security.passwords import validate_password
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


NEUTRAL_LOGIN_ERROR = "Email atau password salah, atau akun belum diverifikasi."
NEUTRAL_RECOVERY_MESSAGE = (
    "Jika email terdaftar, instruksi pemulihan akan dikirim. Periksa kotak masuk dan spam."
)


class AuthError(RuntimeError):
    """Kesalahan autentikasi yang aman ditampilkan ke pengguna."""


class LoginThrottled(AuthError):
    def __init__(self, retry_after_seconds: int) -> None:
        self.retry_after_seconds = retry_after_seconds
        super().__init__(
            f"Terlalu banyak percobaan. Coba lagi dalam {retry_after_seconds} detik."
        )


class SessionUnavailable(AuthError):
    pass


class LogoutBlocked(AuthError):
    pass


class AuthService:
    def __init__(
        self,
        settings: Settings,
        credential_store: CredentialStore,
        *,
        gateway: SupabaseGateway | None = None,
        computer_name: str | None = None,
        clock: Callable[[], float] = time.time,
        browser_open: Callable[[str], bool] | None = None,
        draft_flush: Callable[[], bool] | None = None,
    ) -> None:
        self._settings = settings
        self._credentials = credential_store
        self._gateway = gateway or SupabaseGateway(settings)
        self._computer_name = (computer_name or platform.node() or "PC-KASIR")[:120]
        self._clock = clock
        self._browser_open = browser_open
        self._draft_flush = draft_flush
        self._pending_session: Session | None = None
        self._pending_challenge_id: str | None = None
        self._pending_result: AuthResult | None = None
        self._pending_profile: tuple[str, str] = ("BUMDes", "Kasir")

    @property
    def gateway(self) -> SupabaseGateway:
        return self._gateway

    @property
    def has_pending_verification(self) -> bool:
        return self._pending_session is not None

    @property
    def pending_result(self) -> AuthResult | None:
        """Status aman untuk memulihkan layar verifikasi tanpa membocorkan token."""

        return self._pending_result

    def _hold_pending(
        self,
        session: Session,
        status: AuthStatus,
        message: str,
        *,
        devices: tuple[DeviceInfo, ...] = (),
        otp_status: str = "",
    ) -> AuthResult:
        """Simpan sesi hanya di memori dan bersihkan sesi verified sebelumnya.

        Token tetap berada di memori agar dapat dipakai untuk verifikasi OTP,
        tetapi tidak boleh dipulihkan sebagai sesi aktif setelah aplikasi ditutup.
        """

        try:
            self._credentials.clear_session()
        except CredentialStoreError as exc:
            raise AuthError(str(exc)) from exc
        self._pending_session = session
        self._pending_challenge_id = None
        self._pending_result = AuthResult(
            status,
            message,
            session=session,
            devices=devices,
            otp_status=otp_status,
        )
        return self._pending_result

    def _clear_pending(self) -> None:
        self._pending_session = None
        self._pending_challenge_id = None
        self._pending_result = None

    def _context(
        self,
        session: Session | None = None,
        *,
        device_id: UUID | None = None,
    ) -> RequestContext:
        return RequestContext(
            access_token=session.access_token if session else None,
            device_id=device_id,
        )

    def _session_from_payload(self, payload: Mapping[str, Any]) -> Session:
        try:
            user = payload.get("user") or {}
            expires_at = int(
                payload.get("expires_at")
                or int(self._clock()) + int(payload.get("expires_in", 3600))
            )
            return Session(
                access_token=str(payload["access_token"]),
                refresh_token=str(payload["refresh_token"]),
                expires_at=expires_at,
                user_id=UUID(str(user["id"])),
                email=str(user.get("email") or ""),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise AuthError("Respons sesi dari server tidak valid.") from exc

    @staticmethod
    def _metadata(payload: Mapping[str, Any]) -> dict[str, Any]:
        user = payload.get("user") or {}
        metadata = user.get("user_metadata") or {}
        return dict(metadata) if isinstance(metadata, Mapping) else {}

    def _bootstrap(self, session: Session, store_name: str, display_name: str) -> str | None:
        result = self._gateway.rpc(
            "bootstrap_store",
            {
                "p_store_name": store_name.strip() or "BUMDes",
                "p_display_name": display_name.strip() or "Kasir",
                "p_email": session.email,
            },
            context=self._context(session),
        )
        if not isinstance(result, Mapping):
            raise AuthError("Respons bootstrap toko tidak valid.")
        return str(result.get("store_id")) if result.get("store_id") else None

    def _register_device(self, session: Session, device_id: UUID) -> DeviceRegistration:
        result = self._gateway.rpc(
            "register_device",
            {
                "p_device_id": str(device_id),
                "p_computer_name": self._computer_name,
                "p_device_label": "",
            },
            context=self._context(session, device_id=device_id),
        )
        if not isinstance(result, Mapping):
            raise AuthError("Respons registrasi perangkat tidak valid.")
        return DeviceRegistration.from_dict(dict(result))

    def _activate(
        self,
        session: Session,
        *,
        store_name: str,
        display_name: str,
    ) -> AuthResult:
        try:
            self._bootstrap(session, store_name, display_name)
            device_id = self._credentials.get_or_create_device_id()

            # Logout manual/sesi dicabut mewajibkan OTP walaupun status trusted
            # di server belum sempat dibersihkan (misalnya karena offline).
            if self._credentials.is_otp_required(device_id):
                try:
                    self._gateway.rpc(
                        "mark_device_logged_out",
                        {"p_device_id": str(device_id)},
                        context=self._context(session, device_id=device_id),
                    )
                except SupabaseError as exc:
                    raise AuthError(
                        "Verifikasi OTP belum dapat disiapkan. Sambungkan internet lalu coba lagi."
                    ) from exc

            registration = self._register_device(session, device_id)
        except SupabaseError as exc:
            raise AuthError("Tidak dapat menghubungi server untuk mengaktifkan sesi.") from exc
        except CredentialStoreError as exc:
            raise AuthError(str(exc)) from exc

        self._pending_profile = (store_name, display_name)
        if registration.status == "OTP_REQUIRED":
            return self._hold_pending(
                session,
                AuthStatus.PENDING_VERIFICATION,
                "Verifikasi OTP diperlukan sebelum membuka data kasir.",
                devices=registration.devices,
            )
        if registration.status == "DEVICE_LIMIT":
            return self._hold_pending(
                session,
                AuthStatus.DEVICE_LIMIT,
                "Batas tiga perangkat tercapai. Kelola Perangkat untuk melanjutkan.",
                devices=registration.devices,
            )
        if registration.status == "DEVICE_ID_CONFLICT":
            self._credentials.clear_device_id()
            raise AuthError("Identitas perangkat bentrok dengan toko lain. Silakan masuk lagi.")
        if registration.status != "OK":
            raise AuthError("Perangkat tidak dapat didaftarkan. Hubungi pengelola toko.")

        self._credentials.save_session(session)
        self._credentials.clear_otp_requirement()
        self._clear_pending()
        return AuthResult(
            AuthStatus.AUTHENTICATED,
            "Masuk berhasil.",
            session=session,
            devices=registration.devices,
        )

    def sign_in_password(self, email: str, password: str) -> AuthResult:
        normalized_email = email.strip().lower()
        if not normalized_email or not password:
            raise AuthError(NEUTRAL_LOGIN_ERROR)

        try:
            guard = self._gateway.rpc("check_login_allowed", {"p_email": normalized_email})
            if isinstance(guard, Mapping) and not guard.get("allowed", True):
                raise LoginThrottled(int(guard.get("retry_after_seconds", 30)))
            payload = self._gateway.auth_password(normalized_email, password)
        except LoginThrottled:
            raise
        except SupabaseError as exc:
            try:
                self._gateway.rpc(
                    "record_login_failure",
                    {"p_email": normalized_email},
                )
            except SupabaseError:
                pass
            if exc.status_code == 429:
                raise LoginThrottled(60) from exc
            raise AuthError(NEUTRAL_LOGIN_ERROR) from exc

        session = self._session_from_payload(payload)
        try:
            self._gateway.rpc(
                "record_login_success",
                {"p_email": normalized_email},
                context=self._context(session),
            )
        except SupabaseError:
            # Reset guard tidak boleh mengubah hasil autentikasi yang sudah sah.
            pass
        metadata = self._metadata(payload)
        return self._activate(
            session,
            store_name=str(metadata.get("store_name") or "BUMDes"),
            display_name=str(metadata.get("display_name") or "Kasir"),
        )

    def sign_up_email(
        self,
        *,
        store_name: str,
        display_name: str,
        email: str,
        password: str,
        confirmation: str,
    ) -> AuthResult:
        validation = validate_password(password, confirmation)
        if not validation.valid:
            raise AuthError(" ".join(validation.errors))
        if len(store_name.strip()) < 2 or not display_name.strip():
            raise AuthError("Nama toko dan nama Kasir wajib diisi.")

        metadata = {
            "store_name": store_name.strip(),
            "display_name": display_name.strip(),
            "role": "Kasir",
        }
        try:
            payload = self._gateway.auth_signup(
                email.strip().lower(),
                password,
                metadata=metadata,
            )
        except SupabaseError as exc:
            raise AuthError(
                "Pendaftaran belum dapat diproses. Periksa data atau coba beberapa saat lagi."
            ) from exc

        if not isinstance(payload, Mapping):
            raise AuthError("Respons pendaftaran tidak valid.")
        if not payload.get("access_token"):
            return AuthResult(
                AuthStatus.EMAIL_VERIFICATION_REQUIRED,
                "Periksa email untuk memverifikasi akun sebelum masuk.",
            )

        session = self._session_from_payload(payload)
        return self._activate(session, store_name=store_name, display_name=display_name)

    def recover_password(self, email: str) -> str:
        try:
            self._gateway.auth_recover(email.strip().lower())
        except SupabaseError as exc:
            if exc.status_code is None or exc.status_code >= 500:
                raise AuthError("Layanan pemulihan belum dapat dihubungi. Coba lagi.") from exc
        return NEUTRAL_RECOVERY_MESSAGE

    def verify_email(self, token_hash: str, verification_type: str = "email") -> AuthResult:
        try:
            payload = self._gateway.auth_verify(token_hash, verification_type)
        except SupabaseError as exc:
            raise AuthError("Tautan verifikasi tidak valid atau sudah kedaluwarsa.") from exc
        session = self._session_from_payload(payload)
        metadata = self._metadata(payload)
        return self._activate(
            session,
            store_name=str(metadata.get("store_name") or "BUMDes"),
            display_name=str(metadata.get("display_name") or "Kasir"),
        )

    def start_google_oauth(self, *, store_name: str = "BUMDes", display_name: str = "Kasir") -> AuthResult:
        verifier = create_pkce_pair()
        state = secrets.token_urlsafe(32)
        flow = GoogleOAuthFlow(self._settings)
        opener = self._browser_open or webbrowser.open

        with LoopbackOAuthServer(expected_state=state) as receiver:
            url = flow.authorization_url(
                redirect_uri=receiver.redirect_uri,
                state=state,
                challenge=verifier.challenge,
            )
            if not opener(url):
                raise AuthError("Browser OS tidak dapat dibuka untuk otorisasi Google.")
            try:
                callback = receiver.wait()
            except (TimeoutError, PermissionError, ValueError) as exc:
                raise AuthError(str(exc)) from exc
            flow.verify_state(state, callback.state)

        try:
            payload = self._gateway.auth_pkce(callback.code, verifier.verifier)
        except SupabaseError as exc:
            raise AuthError("Otorisasi Google tidak dapat ditukar menjadi sesi.") from exc
        session = self._session_from_payload(payload)
        metadata = self._metadata(payload)
        return self._activate(
            session,
            store_name=str(metadata.get("store_name") or store_name),
            display_name=str(metadata.get("display_name") or display_name),
        )

    def resume_session(self) -> AuthResult | None:
        try:
            session = self._credentials.load_session()
            device_id = self._credentials.get_or_create_device_id()
        except CredentialStoreError as exc:
            raise AuthError(str(exc)) from exc
        if session is None:
            return None
        if self._credentials.is_otp_required(device_id):
            # Penanda lokal adalah rem terakhir: logout manual/pencabutan tidak
            # boleh hidup kembali sebagai sesi trusted hanya karena proses
            # berhenti sebelum Credential Manager selesai dibersihkan.
            try:
                self._gateway.rpc(
                    "mark_device_logged_out",
                    {"p_device_id": str(device_id)},
                    context=self._context(session, device_id=device_id),
                )
            except SupabaseError:
                pass
            self._credentials.clear_session()
            return AuthResult(
                AuthStatus.DEVICE_INVALID,
                "Sesi berakhir. Masuk lagi dan verifikasi OTP.",
            )

        try:
            if session.is_expired(now=self._clock()):
                payload = self._gateway.auth_refresh(session.refresh_token)
                session = self._session_from_payload(payload)
                self._credentials.save_session(session)
            result = self._gateway.rpc(
                "touch_my_device",
                context=self._context(session, device_id=device_id),
            )
            if isinstance(result, Mapping) and result.get("status") == "DEVICE_INVALID":
                self._credentials.require_otp_on_next_login(device_id)
                self._credentials.clear_session()
                return AuthResult(AuthStatus.DEVICE_INVALID, "Sesi perangkat sudah dicabut.")
            if isinstance(result, Mapping) and result.get("status") == "OTP_REQUIRED":
                self._credentials.require_otp_on_next_login(device_id)
                return self._hold_pending(
                    session,
                    AuthStatus.PENDING_VERIFICATION,
                    "Perangkat ini perlu verifikasi OTP.",
                )
        except SupabaseError as exc:
            if exc.status_code in {400, 401, 403}:
                try:
                    self._gateway.rpc(
                        "mark_device_logged_out",
                        {"p_device_id": str(device_id)},
                        context=self._context(session, device_id=device_id),
                    )
                except SupabaseError:
                    pass
                self._credentials.require_otp_on_next_login(device_id)
                self._credentials.clear_session()
                return AuthResult(AuthStatus.DEVICE_INVALID, "Sesi tidak valid. Silakan masuk lagi.")
            # Offline: sesi lokal dipertahankan untuk Hot Exit; posting tetap terkunci.
            return AuthResult(
                AuthStatus.AUTHENTICATED,
                "Mode offline: sesi dipertahankan, simpan/posting terkunci.",
                session=session,
            )

        return AuthResult(AuthStatus.AUTHENTICATED, "Sesi dilanjutkan.", session=session)

    def _session_for_management(self) -> Session:
        session = self._pending_session
        if session is None:
            session = self._credentials.load_session()
        if session is None:
            raise SessionUnavailable("Sesi tidak tersedia. Silakan masuk kembali.")
        return session

    def list_devices(self) -> tuple[DeviceInfo, ...]:
        session = self._session_for_management()
        device_id = self._credentials.get_or_create_device_id()
        try:
            result = self._gateway.rpc(
                "list_my_devices",
                context=self._context(session, device_id=device_id),
            )
        except SupabaseError as exc:
            raise AuthError("Daftar perangkat tidak dapat diambil.") from exc
        if not isinstance(result, Mapping):
            return ()
        return tuple(DeviceInfo.from_dict(item) for item in result.get("devices", []))

    def revoke_device(self, device_id: UUID) -> tuple[DeviceInfo, ...]:
        session = self._session_for_management()
        current_device_id = self._credentials.get_or_create_device_id()
        try:
            result = self._gateway.rpc(
                "revoke_my_device",
                {"p_device_id": str(device_id)},
                context=self._context(session, device_id=current_device_id),
            )
        except SupabaseError as exc:
            raise AuthError("Perangkat tidak dapat dicabut saat ini.") from exc
        if not isinstance(result, Mapping):
            return ()
        return tuple(DeviceInfo.from_dict(item) for item in result.get("devices", []))

    def retry_device_registration(self) -> AuthResult:
        session = self._session_for_management()
        device_id = self._credentials.get_or_create_device_id()
        try:
            if self._credentials.is_otp_required(device_id):
                try:
                    self._gateway.rpc(
                        "mark_device_logged_out",
                        {"p_device_id": str(device_id)},
                        context=self._context(session, device_id=device_id),
                    )
                except SupabaseError as exc:
                    raise AuthError(
                        "Verifikasi OTP belum dapat disiapkan. Coba lagi saat online."
                    ) from exc
            registration = self._register_device(session, device_id)
        except SupabaseError as exc:
            raise AuthError("Registrasi perangkat belum dapat diulang.") from exc
        if registration.status == "OTP_REQUIRED":
            return self._hold_pending(
                session,
                AuthStatus.PENDING_VERIFICATION,
                "Verifikasi OTP diperlukan untuk mengaktifkan perangkat.",
                devices=registration.devices,
            )
        if registration.status == "DEVICE_LIMIT":
            return self._hold_pending(
                session,
                AuthStatus.DEVICE_LIMIT,
                "Slot perangkat masih penuh.",
                devices=registration.devices,
            )
        if registration.status == "DEVICE_ID_CONFLICT":
            self._credentials.clear_device_id()
            raise AuthError("Identitas perangkat bentrok dengan toko lain. Silakan masuk lagi.")
        if registration.status != "OK":
            raise AuthError("Registrasi perangkat gagal.")
        self._credentials.save_session(session)
        self._credentials.clear_otp_requirement()
        self._clear_pending()
        return AuthResult(
            AuthStatus.AUTHENTICATED,
            "Perangkat berhasil didaftarkan.",
            session=session,
            devices=registration.devices,
        )

    @staticmethod
    def _otp_message(status: str, attempts_remaining: int = 0) -> str:
        messages = {
            "OK": "Perangkat terverifikasi.",
            "INVALID_CODE": (
                f"Kode OTP belum cocok. Sisa percobaan: {attempts_remaining}."
                if attempts_remaining > 0
                else "Kode OTP belum cocok."
            ),
            "EXPIRED": "Kode OTP sudah kedaluwarsa. Minta kode baru.",
            "USED": "Kode OTP sudah dipakai. Minta kode baru.",
            "INVALIDATED": "Kode OTP sudah tidak aktif. Minta kode baru.",
            "TOO_MANY_ATTEMPTS": (
                "Tiga kali salah. Kode dibatalkan; minta kode baru setelah jeda."
            ),
            "DEVICE_LIMIT": "Batas tiga perangkat tercapai. Cabut perangkat lama dahulu.",
            "RESEND_COOLDOWN": "Tunggu hitung mundur sebelum meminta kode baru.",
            "RATE_LIMITED": "Terlalu banyak permintaan OTP. Coba lagi nanti.",
            "DELIVERY_FAILED": "Kode belum dapat dikirim. Periksa tujuan dan coba lagi.",
            "DEVICE_NOT_FOUND": "Perangkat belum terdaftar. Ulangi proses masuk.",
            "AUTH_SESSION_REQUIRED": (
                "Sesi login tidak memiliki identitas sesi yang valid. Masuk kembali."
            ),
            "INVALID_DESTINATION": "Nomor WhatsApp tidak valid.",
            "DESTINATION_NOT_ALLOWED": (
                "Nomor WhatsApp harus sesuai nomor resmi yang diatur server toko."
            ),
            "SERVER_NOT_CONFIGURED": (
                "Layanan OTP belum dikonfigurasi. Hubungi pengelola/pendamping teknis."
            ),
        }
        return messages.get(status, "Verifikasi OTP belum dapat diproses.")

    def request_mfa_otp(
        self,
        channel: str = "email",
        destination: str = "",
    ) -> dict[str, Any]:
        """Minta Edge Function mengirim OTP tanpa menyimpan kode di klien."""

        session = self._pending_session
        if session is None:
            raise AuthError("Sesi verifikasi tidak tersedia. Silakan masuk kembali.")
        normalized_channel = channel.strip().lower()
        if normalized_channel not in {"email", "whatsapp"}:
            raise AuthError("Jalur OTP tidak dikenal.")
        device_id = self._credentials.get_or_create_device_id()
        payload = {
            "action": "send",
            "channel": normalized_channel,
            "device_id": str(device_id),
            "destination": destination.strip(),
        }
        try:
            result = self._gateway.functions_invoke(
                "mfa-otp",
                payload,
                context=self._context(session, device_id=device_id),
            )
        except SupabaseError as exc:
            if exc.status_code in {401, 403}:
                raise AuthError(
                    "Sesi login tidak valid atau kedaluwarsa. Masuk kembali."
                ) from exc
            if exc.status_code == 500:
                raise AuthError(
                    "Layanan OTP belum siap. Hubungi pengelola untuk memeriksa konfigurasi."
                ) from exc
            raise AuthError("Layanan OTP tidak dapat dihubungi. Coba lagi.") from exc
        if not isinstance(result, Mapping):
            raise AuthError("Respons layanan OTP tidak valid.")
        response = dict(result)
        response_status = str(response.get("status", ""))
        if response.get("challenge_id"):
            self._pending_challenge_id = str(response["challenge_id"])
        elif response_status in {
            "RESEND_COOLDOWN",
            "DELIVERY_FAILED",
            "RATE_LIMITED",
            "DEVICE_NOT_FOUND",
            "SERVER_NOT_CONFIGURED",
            "DESTINATION_NOT_ALLOWED",
            "INVALID_DESTINATION",
            "AUTH_SESSION_REQUIRED",
        }:
            self._pending_challenge_id = None
        if response_status == "RESEND_COOLDOWN":
            retry = int(
                response.get("retry_after_seconds")
                or response.get("resend_after_seconds")
                or 60
            )
            if response.get("challenge_id"):
                message = (
                    "Kode sebelumnya masih berlaku. Tunggu "
                    f"{retry} detik untuk meminta kode baru."
                )
            else:
                message = f"Tunggu {retry} detik sebelum meminta kode baru."
            response["message"] = message
        else:
            response.setdefault("message", self._otp_message(response_status))
        return response

    def verify_mfa_otp(
        self,
        code: str,
        *,
        challenge_id: str | None = None,
    ) -> AuthResult:
        """Validasi OTP di Edge Function/database lalu buka sesi perangkat."""

        session = self._pending_session
        if session is None:
            raise AuthError("Sesi verifikasi tidak tersedia. Silakan masuk kembali.")
        normalized_code = "".join(character for character in code.strip() if character.isdigit())
        if len(normalized_code) != 6:
            raise AuthError("Kode OTP harus terdiri dari 6 angka.")
        selected_challenge = (challenge_id or self._pending_challenge_id or "").strip()
        if not selected_challenge:
            raise AuthError("Minta kode OTP terlebih dahulu.")
        device_id = self._credentials.get_or_create_device_id()
        try:
            result = self._gateway.functions_invoke(
                "mfa-otp",
                {
                    "action": "verify",
                    "challenge_id": selected_challenge,
                    "code": normalized_code,
                    "device_id": str(device_id),
                },
                context=self._context(session, device_id=device_id),
            )
        except SupabaseError as exc:
            if exc.status_code in {401, 403}:
                raise AuthError(
                    "Sesi login tidak valid atau kedaluwarsa. Masuk kembali."
                ) from exc
            if exc.status_code == 500:
                raise AuthError(
                    "Layanan OTP belum siap. Hubungi pengelola untuk memeriksa konfigurasi."
                ) from exc
            raise AuthError("Layanan verifikasi OTP tidak dapat dihubungi. Coba lagi.") from exc
        if not isinstance(result, Mapping):
            raise AuthError("Respons verifikasi OTP tidak valid.")

        status = str(result.get("status", ""))
        if status == "OK":
            self._credentials.save_session(session)
            self._credentials.clear_otp_requirement()
            self._clear_pending()
            return AuthResult(
                AuthStatus.AUTHENTICATED,
                "OTP benar. Perangkat ini terverifikasi dan dipercaya.",
                session=session,
                devices=tuple(
                    DeviceInfo.from_dict(item)
                    for item in result.get("devices", [])
                    if isinstance(item, Mapping)
                ),
                otp_status=status,
            )
        devices = tuple(
            DeviceInfo.from_dict(item)
            for item in result.get("devices", [])
            if isinstance(item, Mapping)
        )
        if status == "DEVICE_LIMIT":
            pending = self._hold_pending(
                session,
                AuthStatus.DEVICE_LIMIT,
                self._otp_message(status),
                devices=devices,
                otp_status=status,
            )
            # Tantangan sudah dibatalkan oleh database ketika slot penuh.
            self._pending_challenge_id = None
            return pending
        attempts = int(result.get("attempts_remaining", 0) or 0)
        pending = self._hold_pending(
            session,
            AuthStatus.PENDING_VERIFICATION,
            self._otp_message(status, attempts),
            devices=devices,
            otp_status=status,
        )
        if status == "INVALID_CODE":
            self._pending_challenge_id = selected_challenge
        else:
            # EXPIRED, USED, INVALIDATED, TOO_MANY_ATTEMPTS, dan kegagalan
            # sesi/perangkat tidak boleh memakai ulang tantangan yang sama.
            self._pending_challenge_id = None
        return pending

    def cancel_mfa_verification(self) -> str:
        """Kembali ke Sign In tanpa menyimpan sesi pending ke Credential Manager."""

        session = self._pending_session
        self._clear_pending()
        try:
            device_id = self._credentials.get_or_create_device_id()
            self._credentials.require_otp_on_next_login(device_id)
            self._credentials.clear_session()
        except CredentialStoreError as exc:
            raise AuthError(str(exc)) from exc
        if session is not None:
            try:
                self._gateway.auth_logout(session.access_token, scope="local")
            except SupabaseError:
                pass
        return "Verifikasi dibatalkan. Silakan pilih akun atau masuk kembali."

    def logout(self, *, confirm_offline_local_draft: bool = False) -> str:
        if self._draft_flush is not None and not self._draft_flush():
            if not confirm_offline_local_draft:
                raise LogoutBlocked(
                    "Draf belum dapat dikirim. Konfirmasi simpan draf lokal sebelum logout."
                )

        try:
            session = self._credentials.load_session()
        except CredentialStoreError as exc:
            raise AuthError(str(exc)) from exc

        message = "Logout berhasil pada perangkat ini."
        device_id = self._credentials.get_or_create_device_id()
        if session is not None:
            try:
                self._gateway.rpc(
                    "mark_device_logged_out",
                    {"p_device_id": str(device_id)},
                    context=self._context(session, device_id=device_id),
                )
            except SupabaseError:
                # Penanda lokal tetap memaksa OTP pada login berikutnya.
                pass
            try:
                self._gateway.auth_logout(session.access_token, scope="local")
            except SupabaseError as exc:
                if exc.status_code is None:
                    message = "Logout lokal selesai; draf tetap disimpan di buffer lokal."
                else:
                    message = "Sesi lokal dibersihkan; server tidak dapat dihubungi."
        self._credentials.require_otp_on_next_login(device_id)
        self._credentials.clear_session()
        self._clear_pending()
        return message

    def clear_local_session_after_revocation(self) -> None:
        try:
            device_id = self._credentials.get_or_create_device_id()
            self._credentials.require_otp_on_next_login(device_id)
        except CredentialStoreError:
            pass
        self._credentials.clear_session()
        self._clear_pending()
