"""Jembatan PyWebView <-> UI web. Mendukung mode native (window.pywebview.api)."""
from __future__ import annotations

import json

from .api import API, ApiError


class Bridge:
    def __init__(self, api: API | None = None):
        self._api = api or API()
        self._token = None

    def call(self, method: str, payload_json: str = "{}") -> str:
        try:
            params = json.loads(payload_json or "{}")
        except ValueError:
            params = {}
        token = params.pop("_token", None) or self._token
        user = None
        if token:
            user = self._api.db.one(
                "SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id "
                "WHERE s.token=? AND u.is_active=1", (token,))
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
