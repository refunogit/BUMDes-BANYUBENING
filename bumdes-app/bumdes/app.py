"""Entry point aplikasi desktop BUMDes Banyu Bening (PyWebView + Web UI lokal)."""
from __future__ import annotations

import argparse
import os
import sys
import threading
import time
import webbrowser

from .api import API  # noqa: F401  (inisialisasi modul)
from .bootstrap import backup_daily, init_database
from .config import APP_NAME, APP_VERSION, DATA_DIR, DB_PATH
from .db import Database, get_db, set_db
from .server import create_server, reset_api


def prepare_database():
    db = get_db()
    info = init_database(db)
    backup_daily(db)
    return info


def start_auto_close_worker(interval: int = 60):
    """Worker latar belakang: tutup buku bulanan (akhir bulan 23:59) & tahunan (Des 23:59)."""
    from .closing import run_auto_close
    from .config import get_settings

    def _loop():
        while True:
            try:
                db = get_db()
                settings = get_settings(db)
                if settings.get("auto_close"):
                    done = run_auto_close(db, settings, None)
                    if done:
                        print(f"[auto-close] {len(done)} tutup buku dijalankan otomatis")
            except Exception as exc:  # pragma: no cover - log saja
                print(f"[auto-close] dilewati: {exc}")
            time.sleep(max(30, interval))

    th = threading.Thread(target=_loop, name="auto-close", daemon=True)
    th.start()
    return th


def wait_until_ready(host: str, port: int, timeout: float = 15.0):
    import socket
    start = time.time()
    while time.time() - start < timeout:
        try:
            with socket.create_connection((host, port), timeout=0.6):
                return True
        except OSError:
            time.sleep(0.15)
    return False


def run_browser(host: str, port: int):
    webbrowser.open(f"http://{host}:{port}/")
    print("\nAplikasi berjalan. Tutup jendela ini untuk menghentikan server.\n")


def run_webview(host: str, port: int):
    import webview  # pywebview
    from .webview_bridge import Bridge
    api = API()
    bridge = Bridge(api)
    window = webview.create_window(
        f"{APP_NAME} v{APP_VERSION}",
        f"http://{host}:{port}/",
        js_api=bridge,
        width=1440, height=900, min_size=(1180, 720),
        background_color="#0F172A",
    )
    webview.start(debug=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=f"{APP_NAME} — Kasir & Akuntansi Offline")
    parser.add_argument("--host", default=os.environ.get("BUMDES_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("BUMDES_PORT", "8765")))
    parser.add_argument("--no-webview", action="store_true", help="Jalankan server saja (browser mode)")
    parser.add_argument("--no-browser", action="store_true", help="Jangan buka browser otomatis")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args(argv)

    if args.debug:
        os.environ["BUMDES_DEBUG"] = "1"
        os.environ["BUMDES_VERBOSE"] = "1"

    print(f"╔══════════════════════════════════════════════════╗")
    print(f"  {APP_NAME} v{APP_VERSION}")
    print(f"  Aplikasi Kasir & Akuntansi 100% Offline")
    print(f"  Data: {DB_PATH}")
    print(f"╚══════════════════════════════════════════════════╝")
    info = prepare_database()
    print(f"  Database siap (baru: {info['fresh']}, data contoh: {info['demo']})")

    reset_api()
    server = create_server(args.host, args.port)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, name="http", daemon=True)
    thread.start()
    start_auto_close_worker()
    print(f"  Server lokal: http://{args.host}:{port}/")
    wait_until_ready(args.host, port)

    use_webview = not args.no_webview and not os.environ.get("BUMDES_FORCE_BROWSER")
    if use_webview:
        try:
            import webview  # noqa: F401
            run_webview(args.host, port)
            server.shutdown()
            return 0
        except Exception as exc:
            print(f"  PyWebView tidak tersedia ({exc}). Beralih ke mode browser.")
    if not args.no_browser:
        run_browser(args.host, port)
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\nMenghentikan aplikasi…")
    finally:
        server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
