"""Klien Supabase tipis dengan transport yang dapat diuji.

Modul ini sengaja tidak menyimpan token. Pada tahap P2 token akan disediakan
oléh credential store Windows dan dipasang per request.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping
from uuid import UUID

import httpx

from app.config import Settings


class SupabaseError(RuntimeError):
    """Kesalahan komunikasi atau respons Supabase."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True, slots=True)
class RequestContext:
    access_token: str | None = None
    device_id: UUID | None = None


class SupabaseGateway:
    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        if not settings.supabase_url or not settings.supabase_anon_key:
            raise SupabaseError("Supabase belum dikonfigurasi.")
        self._settings = settings
        self._client = client or httpx.Client(
            timeout=settings.request_timeout_seconds,
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "SupabaseGateway":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _headers(self, context: RequestContext) -> dict[str, str]:
        headers = {
            "apikey": self._settings.supabase_anon_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Client-Info": "bumdes-banyu-bening/0.1.0",
        }
        if context.access_token:
            headers["Authorization"] = f"Bearer {context.access_token}"
        if context.device_id:
            headers["x-device-id"] = str(context.device_id)
        return headers

    @staticmethod
    def _decode_response(response: httpx.Response) -> Any:
        if response.is_success:
            if not response.content:
                return None
            return response.json()
        message = response.text[:500]
        raise SupabaseError(
            f"Supabase HTTP {response.status_code}: {message}",
            status_code=response.status_code,
        )

    def _auth_request(
        self,
        path: str,
        payload: Mapping[str, Any],
        *,
        access_token: str | None = None,
        query: Mapping[str, str] | None = None,
    ) -> Any:
        headers = {
            "apikey": self._settings.supabase_anon_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"
        response = self._client.post(
            f"{self._settings.auth_url}/{path.lstrip('/')}",
            params=dict(query or {}),
            json=dict(payload),
            headers=headers,
        )
        return self._decode_response(response)

    def auth_password(self, email: str, password: str) -> Any:
        return self._auth_request(
            "token",
            {"email": email, "password": password},
            query={"grant_type": "password"},
        )

    def auth_refresh(self, refresh_token: str) -> Any:
        return self._auth_request(
            "token",
            {"refresh_token": refresh_token},
            query={"grant_type": "refresh_token"},
        )

    def auth_pkce(self, auth_code: str, code_verifier: str) -> Any:
        return self._auth_request(
            "token",
            {"auth_code": auth_code, "code_verifier": code_verifier},
            query={"grant_type": "pkce"},
        )

    def auth_signup(
        self,
        email: str,
        password: str,
        *,
        metadata: Mapping[str, Any],
        email_redirect_to: str | None = None,
    ) -> Any:
        payload: dict[str, Any] = {"email": email, "password": password, "data": dict(metadata)}
        if email_redirect_to:
            payload["email_redirect_to"] = email_redirect_to
        return self._auth_request("signup", payload)

    def auth_recover(self, email: str, *, redirect_to: str | None = None) -> Any:
        payload: dict[str, Any] = {"email": email}
        if redirect_to:
            payload["redirect_to"] = redirect_to
        return self._auth_request("recover", payload)

    def auth_verify(self, token_hash: str, verification_type: str) -> Any:
        return self._auth_request(
            "verify",
            {"token_hash": token_hash, "type": verification_type},
        )

    def auth_logout(self, access_token: str, *, scope: str = "local") -> Any:
        return self._auth_request(
            "logout",
            {},
            access_token=access_token,
            query={"scope": scope},
        )

    def select(
        self,
        table: str,
        *,
        query: Mapping[str, str] | None = None,
        context: RequestContext | None = None,
    ) -> Any:
        response = self._client.get(
            f"{self._settings.rest_url}/{table}",
            params=dict(query or {}),
            headers=self._headers(context or RequestContext()),
        )
        return self._decode_response(response)

    def rpc(
        self,
        function_name: str,
        payload: Mapping[str, Any] | None = None,
        *,
        context: RequestContext | None = None,
    ) -> Any:
        response = self._client.post(
            f"{self._settings.rest_url}/rpc/{function_name}",
            json=dict(payload or {}),
            headers=self._headers(context or RequestContext()),
        )
        return self._decode_response(response)

    def functions_invoke(
        self,
        function_name: str,
        payload: Mapping[str, Any] | None = None,
        *,
        context: RequestContext | None = None,
    ) -> Any:
        """Panggil Edge Function resmi; service-role key tidak pernah berada di klien."""

        safe_name = function_name.strip().strip("/")
        if not safe_name or "/" in safe_name:
            raise ValueError("Nama Edge Function tidak valid.")
        response = self._client.post(
            f"{self._settings.supabase_url.rstrip('/')}/functions/v1/{safe_name}",
            json=dict(payload or {}),
            headers=self._headers(context or RequestContext()),
        )
        return self._decode_response(response)

    def health(self, context: RequestContext | None = None) -> dict[str, str]:
        """Memanggil fungsi database `app_health` tanpa membuka data tenant."""

        result = self.rpc("app_health", context=context)
        if not isinstance(result, dict) or result.get("status") != "ok":
            raise SupabaseError("Respons health Supabase tidak valid.")
        return result
