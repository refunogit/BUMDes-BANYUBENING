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
        raise SupabaseError(f"Supabase HTTP {response.status_code}: {message}")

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

    def health(self, context: RequestContext | None = None) -> dict[str, str]:
        """Memanggil fungsi database `app_health` tanpa membuka data tenant."""

        result = self.rpc("app_health", context=context)
        if not isinstance(result, dict) or result.get("status") != "ok":
            raise SupabaseError("Respons health Supabase tidak valid.")
        return result
