"""Titik masuk aplikasi desktop BUMDes Banyu Bening."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
import sys
from typing import Sequence

from dataclasses import asdict
from typing import Any

from app.auth.service import AuthService, LogoutBlocked
from app.config import ConfigurationError, Settings
from app.shell import GlobalShell, ShellLockedError


LOGGER = logging.getLogger("bumdes")
UI_INDEX = Path(__file__).resolve().parent / "ui" / "index.html"


class DesktopApi:
    """API sempit yang boleh dipanggil oleh WebView."""

    def __init__(
        self,
        settings: Settings,
        *,
        auth_service: AuthService | None = None,
    ) -> None:
        self._settings = settings
        self._auth = auth_service
        self.shell = GlobalShell()
        if auth_service is not None:
            self.shell.lock_screen._verifier = self._verify_password

    def _verify_password(self, password: str) -> bool:
        if self._auth is None:
            return False
        try:
            session = self._auth._credentials.load_session()
            if session is None:
                return False
            self._auth.gateway.auth_password(session.email, password)
            return True
        except Exception:
            return False

    def get_status(self) -> dict[str, str | bool]:
        return {
            **self._settings.public_status(),
            "phase": "P20",
            "message": "Implementasi P1–P20 siap UAT; go-live memerlukan sign-off produksi.",
            "online": self.shell.offline.online,
            "save_locked": self.shell.offline.save_locked,
        }

    def get_shell_state(self) -> dict[str, Any]:
        return self.shell.state()

    def get_dashboard(self) -> dict[str, Any]:
        """Kartu dashboard; angka diisi layanan modul saat sesi aktif."""

        def card(key: str, label: str, accent: str, value: int = 0) -> dict[str, Any]:
            return {
                "key": key,
                "label": label,
                "value": value,
                "display": f"Rp {value:,.0f}".replace(",", "."),
                "accent": accent,
                "sparkline": [0, 0, 0, 0, 0, 0],
            }

        return {
            "primary": [
                card("lancar", "Pendapatan Lancar", "green"),
                card("hutang", "Pendapatan dengan Hutang", "yellow"),
                card("total", "Total Pendapatan Tercatat", "sky"),
                card("kas", "Kas Laci", "navy"),
            ],
            "secondary": [
                card("gopay", "Saldo GoPay", "sky"),
                card("piutang", "Piutang Outstanding", "amber"),
                card("omzet", "Omzet Hari Ini", "green"),
                {"key": "stok", "label": "Stok Rendah", "value": 0, "accent": "red"},
            ],
            "months": ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun"],
            "series": [0, 0, 0, 0, 0, 0],
        }

    def set_online(self, online: bool) -> dict[str, Any]:
        return self.shell.set_online(online)

    def recover_sync(self) -> dict[str, Any]:
        return self.shell.recover()

    def lock_screen(self) -> dict[str, Any]:
        return self.shell.lock_screen.lock()

    def unlock_screen(self, password: str) -> dict[str, Any]:
        unlocked = self.shell.lock_screen.unlock(password)
        return {"unlocked": unlocked, **self.shell.lock_screen.state()}

    def set_idle_lock_minutes(self, minutes: int) -> dict[str, Any]:
        value = self.shell.lock_screen.set_idle_limit(minutes)
        return {"idle_limit_minutes": value}

    def register_activity(self) -> dict[str, Any]:
        self.shell.lock_screen.register_activity()
        return self.shell.lock_screen.state()

    def require_official_write(self, action: str = "Simpan/posting") -> dict[str, Any]:
        try:
            self.shell.require_official_write(action)
        except ShellLockedError as exc:
            return {"allowed": False, "message": str(exc)}
        return {"allowed": True, "message": ""}

    def list_devices(self) -> dict[str, Any]:
        if self._auth is None:
            return {"status": "NO_SESSION", "devices": []}
        try:
            return {
                "status": "OK",
                "devices": [asdict(device) for device in self._auth.list_devices()],
            }
        except Exception as exc:
            return {"status": "ERROR", "message": str(exc), "devices": []}

    def revoke_device(self, device_id: str) -> dict[str, Any]:
        if self._auth is None:
            return {"status": "NO_SESSION", "devices": []}
        try:
            from uuid import UUID

            devices = self._auth.revoke_device(UUID(device_id))
            return {"status": "OK", "devices": [asdict(device) for device in devices]}
        except Exception as exc:
            return {"status": "ERROR", "message": str(exc), "devices": []}

    def logout(self, *, confirm_offline_local_draft: bool = False) -> dict[str, Any]:
        if self._auth is None:
            self.shell.lock_screen.lock("Sesi berakhir")
            return {"status": "SIGNED_OUT", "message": "Kembali ke Sign In."}
        try:
            message = self._auth.logout(
                confirm_offline_local_draft=confirm_offline_local_draft
            )
            return {"status": "SIGNED_OUT", "message": message}
        except LogoutBlocked as exc:
            return {"status": "CONFIRM_LOCAL_DRAFT", "message": str(exc)}
        except Exception as exc:
            return {"status": "ERROR", "message": str(exc)}


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def run_desktop(settings: Settings) -> int:
    try:
        import webview
    except ImportError:
        LOGGER.error("pywebview belum terpasang. Jalankan: pip install -r requirements.txt")
        return 2

    if not UI_INDEX.is_file():
        LOGGER.error("Berkas UI tidak ditemukan: %s", UI_INDEX)
        return 2

    api = DesktopApi(settings)
    webview.create_window(
        "BUMDes Banyu Bening — POS & Akuntansi",
        UI_INDEX.as_uri(),
        js_api=api,
        width=1366,
        height=768,
        min_size=(1366, 768),
        background_color="#F5F9FC",
    )
    webview.start(debug=settings.environment == "development")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Aplikasi POS & Akuntansi BUMDes Banyu Bening")
    parser.add_argument(
        "--check",
        action="store_true",
        help="periksa konfigurasi dan keluar tanpa membuka WebView",
    )
    parser.add_argument(
        "--env-file",
        default=".env.local",
        help="lokasi berkas environment (default: .env.local)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        settings = Settings.from_env(args.env_file)
    except ConfigurationError as exc:
        print(f"Konfigurasi tidak valid: {exc}", file=sys.stderr)
        return 2

    configure_logging(settings.log_level)
    if args.check:
        print(json.dumps(settings.public_status(), ensure_ascii=False, sort_keys=True))
        return 0
    return run_desktop(settings)


if __name__ == "__main__":
    raise SystemExit(main())
