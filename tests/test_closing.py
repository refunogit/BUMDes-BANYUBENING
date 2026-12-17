from __future__ import annotations

from uuid import UUID

from app.auth.models import Session
from app.closing import ClosingService


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "run_monthly_closing":
            return {"status": "OK", "period_id": str(UUID(int=1))}
        if name == "begin_year_end_grace":
            return {"status": "GRACE", "grace_until": "2027-01-01T01:00:00+07:00"}
        if name == "run_yearly_closing":
            return {"status": "OK", "net_income": 799000, "closing_journal_id": str(UUID(int=2))}
        if name == "reopen_period":
            return {"status": "OK", "period_id": payload["p_period_id"]}
        if name == "get_closing_dashboard":
            return {"year": payload["p_year"], "months": [], "year_period": {"status": "OPEN"}}
        return {}


def test_closing_service_month_year_grace_reopen_and_dashboard() -> None:
    gateway = FakeGateway()
    session = Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=3),
        email="kasir@example.test",
    )
    service = ClosingService(gateway, session=session, device_id=UUID(int=4))  # type: ignore[arg-type]
    period_id = UUID(int=5)

    assert service.close_month(year=2026, month=12)["status"] == "OK"
    assert service.begin_year_end_grace(year=2026)["status"] == "GRACE"
    assert service.close_year(year=2026, force=True)["net_income"] == 799000
    assert service.reopen(
        period_id=period_id,
        reason="Audit",
        approval_password="Rahasia123",
    )["status"] == "OK"
    assert service.dashboard(year=2026)["year_period"]["status"] == "OPEN"

    assert gateway.calls[2][1] == {"p_year": 2026, "p_force": True}
    assert gateway.calls[3][1]["p_approval_password"] == "Rahasia123"
