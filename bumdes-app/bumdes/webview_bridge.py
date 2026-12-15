"""Jembatan PyWebView <-> UI web. Mendukung mode native (window.pywebview.api)."""
from __future__ import annotations

import json

from .api import API, ApiError


# Metode yang boleh dipanggil tanpa sesi. Selain ini wajib login.
PUBLIC_METHODS = {"login", "health", "status", "ping"}


class Bridge:
    def __init__(self, api: API | None = None):
        self._api = api or API()
        self._token = None

    def _do_logout(self, token: str | None, user: dict | None = None) -> str:
        """Hapus sesi di database dan lupakan token jembatan."""
        try:
            if token:
                self._api.db.execute("DELETE FROM sessions WHERE token=?", (token,))
                self._api.db.commit()
                if user:
                    self._api._log(user, "logout", "Keluar aplikasi (native)")
        except Exception:
            try:
                self._api.db.rollback()
            except Exception:
                pass
        self._token = None
        return json.dumps({"ok": True, "data": {"ok": True}})

    def _user_for(self, token: str | None) -> dict | None:
        """Validasi token jembatan: aktif, pengguna aktif, dan belum kedaluwarsa.

        Tanpa pemeriksaan masa berlaku, token yang sudah mati di jalur HTTP
        masih bisa dipakai lewat jembatan native.
        """
        if not token:
            return None
        row = self._api.db.one(
            "SELECT u.*, s.last_seen FROM sessions s JOIN users u ON u.id=s.user_id "
            "WHERE s.token=? AND u.is_active=1", (token,))
        if not row:
            return None
        from datetime import datetime, timedelta
        from .server import SESSION_IDLE_MINUTES
        try:
            seen = datetime.fromisoformat(str(row["last_seen"]))
            if datetime.now() - seen > timedelta(minutes=SESSION_IDLE_MINUTES):
                self._api.db.execute("DELETE FROM sessions WHERE token=?", (token,))
                self._api.db.commit()
                return None
        except (TypeError, ValueError):
            return None
        return dict(row)

    def call(self, method: str, payload_json: str = "{}") -> str:
        try:
            params = json.loads(payload_json or "{}")
        except ValueError:
            params = {}
        token = params.pop("_token", None) or self._token
        user = self._user_for(token)
        # Logout selalu diizinkan dan harus benar-benar mematikan sesi,
        # termasuk menghapus token di database — bukan sekadar melupakan token.
        if method == "logout":
            return self._do_logout(token, user)
        # Otorisasi: metode data tidak boleh dijalankan tanpa sesi yang sah.
        if method not in PUBLIC_METHODS and not user:
            return json.dumps({"ok": False, "error": "Sesi berakhir. Silakan login kembali."})
        try:
            data = self._api.dispatch(method, params, user)
            return json.dumps({"ok": True, "data": data}, ensure_ascii=False, default=str)
        except ApiError as exc:
            return json.dumps({"ok": False, "error": exc.message})
        except Exception as exc:
            return json.dumps({"ok": False, "error": str(exc)})

    def set_token(self, token: str) -> bool:
        self._token = token or None
        return True

    def logout(self) -> bool:
        """Hapus sesi jembatan dan sesi database sekaligus."""
        self._do_logout(self._token, self._user_for(self._token))
        return True

    def quit_app(self) -> bool:
        import webview
        for window in webview.windows:
            window.destroy()
        return True

    def toggle_fullscreen(self) -> bool:
        import webview
        if webview.windows:
            win = webview.windows[0]
            win.toggle_fullscreen()
        return True

    def minimize(self) -> bool:
        import webview
        if webview.windows:
            webview.windows[0].minimize()
        return True

    def health(self) -> str:
        return json.dumps({"ok": True, "bridge": True})
