from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import UUID

from pypdf import PdfReader

from app.auth.models import Session
from app.invoices import InvoiceDocument, InvoiceItem, generate_invoice_pdf
from app.receivables import ReceivableService


class FakeGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, payload=None, *, context=None):
        self.calls.append((name, dict(payload or {})))
        if name == "record_installment":
            return {"status": "OK", "outstanding": "200000", "receivable_status": "OPEN"}
        if name == "create_pemdes_invoice":
            return {"status": "OK", "receivable_id": str(UUID(int=1))}
        if name == "get_receivables_overview":
            return {"items": [], "totals": {"outstanding": "200000"}}
        if name == "get_revenue_cards":
            return {"lancar": "100000", "hutang": "200000", "total_tercatat": "300000"}
        return {"status": "OK"}


def test_receivable_service_installment_and_cards() -> None:
    gateway = FakeGateway()
    session = Session(
        access_token="token",
        refresh_token="refresh",
        expires_at=9999999999,
        user_id=UUID(int=2),
        email="kasir@example.test",
    )
    service = ReceivableService(gateway, session=session, device_id=UUID(int=3))  # type: ignore[arg-type]
    request_id = UUID(int=4)

    result = service.record_installment(
        receivable_id=UUID(int=5),
        amount=Decimal("100000"),
        payment_method="TUNAI",
        paid_at="2026-12-17T15:00:00+07:00",
        note="Cicilan pertama",
        client_request_id=request_id,
    )
    cards = service.get_revenue_cards(start="2026-12-01", end="2026-12-31")
    overview = service.get_overview(as_of="2026-12-31")

    assert result["outstanding"] == "200000"
    assert cards["total_tercatat"] == "300000"
    assert overview["totals"]["outstanding"] == "200000"
    assert gateway.calls[0][1]["p_client_request_id"] == str(request_id)
    assert gateway.calls[1][1]["p_start"] == "2026-12-01"


def test_invoice_pdf_is_selectable_f4_and_has_bookmark(tmp_path: Path) -> None:
    output = tmp_path / "invoice.pdf"
    document = InvoiceDocument(
        company_name="BUMDes Banyu Bening",
        company_address="Jl. Banyu Bening No. 1",
        company_phone="081234567890",
        company_email="bumdes@example.test",
        customer_name="Pemdes Banyu Bening",
        invoice_no="INV-PEMDES-002",
        reference="INV-PEMDES-002",
        invoice_date=date(2026, 12, 17),
        due_date=date(2027, 1, 17),
        status="SEBAGIAN",
        items=(
            InvoiceItem(
                code="AIR-001",
                name="Tagihan air Desember",
                quantity=Decimal("1"),
                unit_price=Decimal("300000"),
                total=Decimal("300000"),
            ),
        ),
        subtotal=Decimal("300000"),
        discount=Decimal("0"),
        total=Decimal("300000"),
        paid=Decimal("100000"),
        outstanding=Decimal("200000"),
        notes="Pembayaran dapat dilakukan melalui kasir.",
        terms=("Pembayaran sesuai jatuh tempo.", "Cantumkan nomor invoice saat membayar."),
        signature_place="Banyu Bening",
        signature_name="Pengurus BUMDes",
    )

    result = generate_invoice_pdf(document, output)
    reader = PdfReader(result)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)

    assert result == output
    assert output.read_bytes().startswith(b"%PDF")
    assert len(reader.pages) == 1
    assert "BUMDes Banyu Bening" in text
    assert "INV-PEMDES-002" in text
    assert "Tagihan air Desember" in text
    assert "200.000" in text
    assert len(reader.outline) >= 1