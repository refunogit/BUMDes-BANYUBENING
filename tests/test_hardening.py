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
