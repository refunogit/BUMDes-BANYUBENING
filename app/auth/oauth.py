"""Google OAuth loopback + PKCE + state untuk aplikasi desktop."""

from __future__ import annotations

import base64
import hashlib
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import secrets
import threading
from urllib.parse import parse_qs, urlencode, urlparse
from dataclasses import dataclass

from app.config import Settings


GOOGLE_DRIVE_FILE_SCOPE = "https://www.googleapis.com/auth/drive.file"


@dataclass(frozen=True, slots=True)
class PKCEPair:
    verifier: str
    challenge: str
    method: str = "S256"


def create_pkce_pair() -> PKCEPair:
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return PKCEPair(verifier=verifier, challenge=challenge)


@dataclass(frozen=True, slots=True)
class OAuthCallback:
    code: str
    state: str


class LoopbackOAuthServer:
    """Server loopback sekali pakai; selalu ditutup setelah callback/timeout."""

    def __init__(self, timeout_seconds: float = 180.0) -> None:
        self.timeout_seconds = timeout_seconds
        self._event = threading.Event()
        self._result: dict[str, str] = {}
        self._thread: threading.Thread | None = None
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802 - nama API stdlib
                parsed = urlparse(self.path)
                if parsed.path != "/callback":
                    self.send_error(404)
                    return
                query = parse_qs(parsed.query)
                outer._result = {key: values[0] for key, values in query.items() if values}
                outer._event.set()
                body = (
                    "<!doctype html><html lang='id'><meta charset='utf-8'>"
                    "<title>BUMDes</title><body style='font-family:Arial;padding:32px'>"
                    "<h2>Otorisasi diterima</h2><p>Anda dapat kembali ke aplikasi BUMDes."
                    " Jendela ini akan ditutup.</p></body></html>"
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_: object) -> None:
                return

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self.port = int(self._server.server_address[1])
        self.redirect_uri = f"http://127.0.0.1:{self.port}/callback"

    def __enter__(self) -> "LoopbackOAuthServer":
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def wait(self) -> OAuthCallback:
        if not self._event.wait(self.timeout_seconds):
            raise TimeoutError("Batas waktu otorisasi Google habis.")
        if self._result.get("error"):
            raise PermissionError("Otorisasi Google ditolak atau gagal.")
        code = self._result.get("code", "")
        state = self._result.get("state", "")
        if not code or not state:
            raise ValueError("Callback OAuth tidak memiliki code/state lengkap.")
        return OAuthCallback(code=code, state=state)

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None


class GoogleOAuthFlow:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def authorization_url(self, *, redirect_uri: str, state: str, challenge: str) -> str:
        if not self._settings.supabase_url:
            raise ValueError("Supabase belum dikonfigurasi.")
        query = urlencode(
            {
                "provider": "google",
                "redirect_to": redirect_uri,
                "code_challenge": challenge,
                "code_challenge_method": "s256",
                "state": state,
                "scopes": f"openid email profile {GOOGLE_DRIVE_FILE_SCOPE}",
            }
        )
        return f"{self._settings.auth_url}/authorize?{query}"

    @staticmethod
    def verify_state(expected: str, received: str) -> None:
        if not secrets.compare_digest(expected, received):
            raise PermissionError("State OAuth tidak cocok; kemungkinan percobaan pembajakan.")
