"""P20 hardening: QC gate, keamanan, installer, manual, dan UAT."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_qc_dan_go_live_gate_mencakup_invariant_bisnis():
    sql = (ROOT / "supabase/migrations/20261217002100_p20_hardening.sql").read_text(
        encoding="utf-8"
    )
    for check in (
        "I1_BALANCE",
        "I8_AUDIT_CHAIN",
        "I10_I14_RLS_DEVICE",
        "I12_PAYROLL_UNIQUE",
        "I15_ROTATION_VERIFY",
        "I22_ARCHIVE_VERIFIED",
        "SECURITY",
    ):
        assert check in sql
    assert "chain_sequence" in sql
    assert "ARSIP" in sql and "verified_at" in sql


def test_manual_dan_uat_online_tersedia():
    manual = (ROOT / "docs/manual/MANUAL-PENGGUNA.md").read_text(encoding="utf-8")
    uat = (ROOT / "docs/uat/UAT-P20.md").read_text(encoding="utf-8")
    for section in ("Instalasi", "Masuk dan perangkat", "Piutang dan cicilan", "Kunci Layar"):
        assert section in manual
    for qc in (f"Q{number}" for number in range(1, 13)):
        assert qc in uat


def test_installer_windows_dan_spec_tersedia():
    spec = (ROOT / "bumdes.spec").read_text(encoding="utf-8")
    installer = (ROOT / "installer.iss").read_text(encoding="utf-8")
    build = (ROOT / "scripts/build_installer.ps1").read_text(encoding="utf-8")
    assert 'target_arch="x86_64"' in spec
    assert "PrivilegesRequired=lowest" in installer
    assert "ArchitecturesAllowed=x64compatible" in installer
    assert "PyInstaller" in build and "iscc" in build
    assert 'assets" / "logo" / "bumdes.ico"' in spec
    assert "SetupIconFile=assets\\logo\\bumdes.ico" in installer


def test_logo_windows_ui_dan_sumber_tersedia():
    logo_dir = ROOT / "assets/logo"
    icon = logo_dir / "bumdes.ico"
    assert icon.stat().st_size > 1000
    assert icon.read_bytes()[:4] == b"\x00\x00\x01\x00"
    assert (logo_dir / "bumdes-logo.svg").is_file()
    for size in (256, 512, 1024):
        path = logo_dir / f"bumdes-logo-{size}.png"
        assert path.is_file() and path.stat().st_size > 1000
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    ui_logo = ROOT / "app/ui/static/logo.png"
    assert ui_logo.is_file() and ui_logo.stat().st_size > 500
    html = (ROOT / "app/ui/index.html").read_text(encoding="utf-8")
    assert html.count('../static/logo.png') >= 3
