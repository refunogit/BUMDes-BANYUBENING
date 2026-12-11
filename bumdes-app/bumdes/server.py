"""HTTP server lokal (ThreadingHTTPServer) untuk UI web aplikasi."""
from __future__ import annotations

import json
import mimetypes
import os
import socket
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from .api import API, ApiError
from .config import ASSETS_DIR, DATA_DIR, WEB_DIR
from .db import get_db

MIME = {
    ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
    ".svg": "image/svg+xml", ".webp": "image/webp", ".ico": "image/x-icon",
    ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf",
    ".pdf": "application/pdf", ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xls": "application/vnd.ms-excel", ".csv": "text/csv; charset=utf-8",
    ".txt": "text/plain; charset=utf-8", ".bin": "application/octet-stream",
}

api_instance: API | None = None
db_holder = {"db": None}


def get_api() -> API:
    global api_instance
    if api_instance is None:
        api_instance = API()
    return api_instance


def reset_api():
    global api_instance
    api_instance = None


def _read_json(handler) -> dict:
    length = int(handler.headers.get("Content-Length") or 0)
    if length <= 0:
        return {}
    raw = handler.rfile.read(length)
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise ApiError("Body bukan JSON yang valid", 400)


def _session_user(handler):
    token = handler.headers.get("X-Session-Token") or ""
    if not token:
        auth = handler.headers.get("Authorization") or ""
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
    if not token:
        return None
    db = get_db()
    row = db.one(
        "SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=? AND u.is_active=1",
        (token,))
    return row


class Handler(BaseHTTPRequestHandler):
    server_version = "BUMDesPOS/1.0"

    def log_message(self, fmt, *args):
        if os.environ.get("BUMDES_VERBOSE"):
            sys.stderr.write("[http] " + (fmt % args) + "\n")

    # -- responses -----------------------------------------------------
    def _send(self, status: int, body: bytes, ctype: str = "application/json; charset=utf-8",
              extra: dict | None = None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, val in (extra or {}).items():
            self.send_header(key, val)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, status: int, payload):
        self._send(status, json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8"),
                   extra={"Access-Control-Allow-Origin": "*"})

    def _error(self, status: int, message: str, detail: str = ""):
        self._json(status, {"ok": False, "error": message, "detail": detail if os.environ.get("BUMDES_DEBUG") else ""})

    # -- CORS ----------------------------------------------------------
    def _cors(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Session-Token, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def do_OPTIONS(self):
        self._cors()

    # -- GET -----------------------------------------------------------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            if path in ("/", "/index.html"):
                return self._serve_file(WEB_DIR / "index.html")
            if path.startswith("/files/"):
                return self._serve_safe(DATA_DIR / path[len("/files/"):])
            if path.startswith("/assets/"):
                return self._serve_safe(WEB_DIR / path.lstrip("/"), fallback=ASSETS_DIR)
            if path == "/api/ping":
                return self._json(200, {"ok": True, "app": "BUMDes Banyu Bening"})
            if path.startswith("/api/"):
                return self._api_get(path[len("/api/"):], parse_qs(parsed.query))
            return self._serve_safe(WEB_DIR / path.lstrip("/"))
        except ApiError as exc:
            self._error(exc.code, exc.message)
        except Exception as exc:
            traceback.print_exc()
            self._error(500, "Terjadi kesalahan server", str(exc))

    def _api_get(self, path: str, query: dict):
        # GET untuk kebutuhan ringan/preview (mis. ?m=health)
        method = path.strip("/") or (query.get("m") or [""])[0]
        params = {k: v[0] for k, v in query.items() if k != "m"}
        user = _session_user(self)
        if method not in ("health", "status", "ping", "sale_receipt", "bootstrap", "invoices", "products",
                          "sales", "dashboard", "receivables", "customers"):
            if not user:
                return self._error(401, "Belum login")
        data = get_api().dispatch(method, params, user)
        self._json(200, {"ok": True, "data": data})

    def _serve_safe(self, path: Path, fallback: Path | None = None):
        path = path.resolve()
        roots = [WEB_DIR.resolve(), DATA_DIR.resolve(), ASSETS_DIR.resolve()]
        if not any(str(path).startswith(str(r)) for r in roots):
            return self._error(403, "Akses ditolak")
        if not path.exists() and fallback:
            alt = (fallback / path.name).resolve()
            if str(alt).startswith(str(ASSETS_DIR.resolve())) and alt.exists():
                path = alt
        if not path.exists() or path.is_dir():
            return self._error(404, "File tidak ditemukan")
        self._serve_file(path)

    def _serve_file(self, path: Path, download: bool = False):
        if not path.exists():
            return self._error(404, "File tidak ditemukan")
        data = path.read_bytes()
        ctype = MIME.get(path.suffix.lower()) or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        extra = {}
        if download:
            extra["Content-Disposition"] = f'attachment; filename="{path.name}"'
        # izinkan preview di iframe (sandbox)
        extra["Content-Security-Policy"] = "frame-ancestors *"
        self._send(200, data, ctype, extra)

    # -- POST ----------------------------------------------------------
    def do_POST(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            if path == "/api":
                body = _read_json(self)
                method = body.get("method") or ""
                params = body.get("params") or {}
                token = body.get("token") or self.headers.get("X-Session-Token")
                user = None
                if token:
                    user = get_db().one(
                        "SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id "
                        "WHERE s.token=? AND u.is_active=1", (token,))
                if method in ("login",):
                    user = None
                elif not user and method not in ("bootstrap", "health"):
                    return self._error(401, "Sesi berakhir. Silakan login kembali.")
                data = get_api().dispatch(method, params, user)
                return self._json(200, {"ok": True, "data": data})
            if path.startswith("/api/"):
                method = path[len("/api/"):].strip("/")
                body = _read_json(self)
                user = _session_user(self)
                if method not in ("login", "health", "bootstrap") and not user:
                    return self._error(401, "Belum login")
                data = get_api().dispatch(method, body, user)
                return self._json(200, {"ok": True, "data": data})
            return self._error(404, "Endpoint tidak ditemukan")
        except ApiError as exc:
            self._json(exc.code, {"ok": False, "error": exc.message})
        except Exception as exc:
            traceback.print_exc()
            self._json(500, {"ok": False, "error": f"Kesalahan server: {exc}"})


def find_free_port(preferred: int, host: str = "127.0.0.1") -> int:
    for port in range(preferred, preferred + 60):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, port))
                return port
            except OSError:
                continue
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return s.getsockname()[1]


def create_server(host: str = "127.0.0.1", port: int = 8765) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server


def run(host: str = "127.0.0.1", port: int | None = None, blocking: bool = True):
    server = create_server(host, port or 8765)
    url = f"http://{host}:{server.server_address[1]}/"
    if blocking:
        print(f"BUMDes Banyu Bening berjalan di {url}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return server, url
