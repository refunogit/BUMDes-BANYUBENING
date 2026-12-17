from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_edge_function_has_otp_and_provider_security_contract() -> None:
    source = (ROOT / "supabase/functions/mfa-otp/index.ts").read_text()

    assert "crypto.getRandomValues" in source
    assert "OTP_TTL_SECONDS = 300" in source
    assert '"HMAC"' in source
    assert "code_hmac" in source
    assert "auth.getUser(" in source
    assert "accessToken" in source
    assert 'request.headers.get("x-device-id")' in source
    for secret in (
        "OTP_PEPPER",
        "RESEND_API_KEY",
        "BREVO_API_KEY",
        "FONNTE_TOKEN",
        "WABLAS_TOKEN",
        "WHATSAPP_CLOUD_TOKEN",
        "OTP_WHATSAPP_TO",
        "OTP_WHATSAPP_ALLOWED_NUMBERS",
    ):
        assert secret in source


def test_mfa_screen_has_required_controls() -> None:
    html = (ROOT / "app/ui/index.html").read_text()

    for element_id in (
        "mfa-destination",
        "mfa-expiry",
        "mfa-resend",
        "mfa-cancel",
        "mfa-code",
        "device-limit-manage",
        "device-limit-retry",
    ):
        assert f'id="{element_id}"' in html
    assert "Ganti Akun" in html


def test_p21_migration_enforces_server_side_access_and_otp_rules() -> None:
    sql = (ROOT / "supabase/migrations/20261217002200_p21_mfa_otp.sql").read_text()

    assert "d.mfa_verified_at is not null" in sql
    assert "d.trusted_at is not null" in sql
    assert "d.mfa_session_id = app.current_session_id()" in sql
    assert "auth_session_id uuid not null" in sql
    assert "mfa_session_id = p_session_id" in sql
    assert "revoke all on public.auth_otp_challenges from anon, authenticated" in sql
    assert "interval '60 seconds'" in sql
    assert "attempts + 1 >= max_attempts" in sql
    assert "p_ttl_seconds < 180 or p_ttl_seconds > 300" in sql
    assert "grant execute on function public.verify_mfa_otp_challenge" in sql
    assert "to service_role" in sql
    assert "challenge_active" in sql
    assert "DEVICE_MISMATCH" in sql


def test_readme_documents_mfa_providers_and_operation() -> None:
    readme = (ROOT / "README.md").read_text()

    for required in (
        "Masuk dengan Google + kode OTP",
        "Menyiapkan OTP MFA untuk Google dan perangkat baru",
        "Resend",
        "Brevo",
        "Fonnte",
        "Wablas",
        "WhatsApp Cloud API",
        "cooldown 60 detik",
        "Tiga kali salah",
        "Kelola Perangkat",
        "Ganti Akun",
        "OTP dan perangkat trusted",
        "OTP_WHATSAPP_TO",
        "OTP_WHATSAPP_ALLOWED_NUMBERS",
        "DESTINATION_NOT_ALLOWED",
        "State OAuth tidak cocok",
        "AUTH_SESSION_REQUIRED",
        "mfa_session_id",
    ):
        assert required in readme
