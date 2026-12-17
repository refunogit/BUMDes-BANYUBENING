"""Titik masuk aplikasi desktop BUMDes Banyu Bening."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
import sys
from typing import Sequence

from app.config import ConfigurationError, Settings


LOGGER = logging.getLogger("bumdes")
UI_INDEX = Path(__file__).resolve().parent / "ui" / "index.html"


class DesktopApi:
    """API sempit yang boleh dipanggil oleh WebView."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def get_status(self) -> dict[str, str | bool]:
        return {
            **self._settings.public_status(),
            "phase": "P1",
            "message": "Fondasi aplikasi siap; modul operasional belum diaktifkan.",
        }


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
