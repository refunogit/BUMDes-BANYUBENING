from __future__ import annotations

from uuid import UUID

import httpx
import pytest

from app.config import Settings
from app.supabase_client import RequestContext, SupabaseError, SupabaseGateway


@pytest.fixture
def settings() -> Settings:
    return Settings(
        environment="test",
        supabase_url="https://supabase.example.test",
        supabase_anon_key="anon-test",
    )


def test_health_adds_auth_device_and_apikey(settings: Settings) -> None:
    captured: dict[str, httpx.Request] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["request"] = request
        return httpx.Response(200, json={"status": "ok", "server_time": "2026-12-17T00:00:00Z"})

    gateway = SupabaseGateway(settings, transport=httpx.MockTransport(handler))
    context = RequestContext(
        access_token="access-token",
        device_id=UUID("30000000-0000-4000-8000-000000000001"),
    )

    result = gateway.health(context)

    assert result["status"] == "ok"
    request = captured["request"]
    assert request.url.path == "/rest/v1/rpc/app_health"
    assert request.headers["apikey"] == "anon-test"
    assert request.headers["authorization"] == "Bearer access-token"
    assert request.headers["x-device-id"] == str(context.device_id)
    gateway.close()


def test_select_sends_filters(settings: Settings) -> None:
    captured: dict[str, httpx.Request] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["request"] = request
        return httpx.Response(200, json=[{"code": "ATK-001"}])

    with SupabaseGateway(settings, transport=httpx.MockTransport(handler)) as gateway:
        rows = gateway.select("products", query={"select": "code", "code": "eq.ATK-001"})

    assert rows == [{"code": "ATK-001"}]
    assert captured["request"].url.params["select"] == "code"
    assert captured["request"].url.params["code"] == "eq.ATK-001"


def test_http_error_is_explicit(settings: Settings) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"message": "RLS denied"})

    with SupabaseGateway(settings, transport=httpx.MockTransport(handler)) as gateway:
        with pytest.raises(SupabaseError, match="HTTP 403"):
            gateway.select("products")


def test_missing_configuration_fails_fast() -> None:
    with pytest.raises(SupabaseError, match="belum dikonfigurasi"):
        SupabaseGateway(Settings(environment="test", supabase_url="", supabase_anon_key=""))


def test_functions_invoke_uses_edge_function_path_and_auth_context(settings: Settings) -> None:
    captured: dict[str, httpx.Request] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["request"] = request
        return httpx.Response(200, json={"status": "OK"})

    with SupabaseGateway(settings, transport=httpx.MockTransport(handler)) as gateway:
        context = RequestContext(
            access_token="access-token",
            device_id=UUID("30000000-0000-4000-8000-000000000001"),
        )
        result = gateway.functions_invoke(
            "mfa-otp",
            {"action": "send"},
            context=context,
        )

    request = captured["request"]
    assert result == {"status": "OK"}
    assert request.url.path == "/functions/v1/mfa-otp"
    assert request.headers["authorization"] == "Bearer access-token"
    assert request.headers["x-device-id"] == str(context.device_id)
