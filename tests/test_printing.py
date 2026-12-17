from __future__ import annotations

import os
import time
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from app.printing.queue import PrintQueue, PrintStatus, PrinterService
from app.printing.receipts import (
    SIZE_DOUBLE,
    SIZE_DOUBLE_HEIGHT,
    DigitalReceipt,
    PlnPostpaidReceipt,
    ReceiptHeader,
    ReceiptKind,
    SaleReceipt,
    SaleReceiptItem,
    TokenReceipt,
    build_receipt,
    round_up_500,
)


def header(kind_name: str = "TEST") -> ReceiptHeader:
    return ReceiptHeader(
        address="Jl. Banyu Bening No. 1",
        phone="081234567890",
        transaction_no=f"NT-{kind_name}-001",
        transaction_at=datetime(2026, 12, 17, 10, 30, 45),
        cashier_name="Kasir Utama",
    )


def test_sale_receipt_32_columns_discount_and_duplicate() -> None:
    receipt = SaleReceipt(
        header=ReceiptHeader(
            address="Jl. Banyu Bening No. 1",
            phone="081234567890",
            transaction_no="NT-20261217-000001",
            transaction_at=datetime(2026, 12, 17, 10, 30, 45),
            cashier_name="Kasir Utama",
            duplicate=True,
        ),
        items=(
            SaleReceiptItem(
                name="Pensil 2B Premium Dengan Penghapus",
                quantity=Decimal("2"),
                unit_name="pcs",
                unit_price=Decimal("3000"),
                line_total=Decimal("6000"),
                discount_amount=Decimal("600"),
            ),
        ),
        subtotal=Decimal("6000"),
        discount_total=Decimal("1000"),
        total=Decimal("5000"),
        payment_method="TUNAI",
        paid_amount=Decimal("10000"),
        change_amount=Decimal("5000"),
    )

    document = build_receipt(receipt)

    assert document.kind is ReceiptKind.SALE
    assert all(len(line) <= 32 for line in document.text.splitlines())
    assert "DUPLIKAT" in document.text
    assert "Ksr : Kasir Utama" in document.text
    assert "Diskon" in document.text
    assert "TOTAL Rp 5.000" in document.text
    assert "Kembali" in document.text
    assert b"\x1dV\x00" in document.escpos


def test_postpaid_receipt_has_rounding_and_double_line_footer() -> None:
    receipt = PlnPostpaidReceipt(
        header=header("PLN"),
        customer_id="123456789012",
        customer_name="Pelanggan Listrik",
        tariff_power="R1/900 VA",
        bill_amount=Decimal("22240"),
        usage="100 kWh",
        period="12/2026",
        bank_admin=Decimal("1900"),
        service_fee=Decimal("2500"),
        penalty=Decimal("0"),
        rounded_total=round_up_500(Decimal("26640")),
    )

    document = build_receipt(receipt)

    assert receipt.rounded_total == Decimal("27000")
    assert all(len(line) <= 32 for line in document.text.splitlines())
    assert "(dibulatkan ke kelipatan Rp500)" in document.text
    assert "Hubungi PLN 123" in document.text
    assert "Bukti pembayaran loket BUMDes" in document.text
    assert "Banyu Bening" in document.text
    assert "TOTAL BAYAR Rp 27.000" in document.text


def test_token_receipt_is_double_height_normal_width_24_chars() -> None:
    receipt = TokenReceipt(
        header=header("TOKEN"),
        customer_id="123456789012",
        customer_name="Pelanggan Token",
        tariff_power="R1/1300 VA",
        nominal=Decimal("50000"),
        service_fee=Decimal("2000"),
        total=Decimal("52000"),
        token="12345678901234567890",
    )

    document = build_receipt(receipt)
    grouped = b"1234 5678 9012 3456 7890"

    assert all(len(line) <= 32 for line in document.text.splitlines())
    assert "1234 5678 9012 3456 7890" in document.text
    assert SIZE_DOUBLE_HEIGHT + grouped in document.escpos
    assert SIZE_DOUBLE + grouped not in document.escpos


def test_pulsa_data_and_ewallet_receipts_have_correct_confirmation() -> None:
    for kind, message in (
        (ReceiptKind.PULSA, "pulsa telah masuk"),
        (ReceiptKind.DATA_PACKAGE, "paket telah masuk"),
        (ReceiptKind.EWALLET, "saldo telah masuk"),
    ):
        receipt = DigitalReceipt(
            header=header(kind.value),
            kind=kind,
            destination_label="NO HP" if kind is not ReceiptKind.EWALLET else "NO AKUN",
            destination="081234567890",
            product_name="Paket Internet Bulanan Ekstra",
            nominal=Decimal("30000"),
            service_fee=Decimal("0") if kind is ReceiptKind.DATA_PACKAGE else Decimal("2000"),
            total=Decimal("30000") if kind is ReceiptKind.DATA_PACKAGE else Decimal("32000"),
        )
        document = build_receipt(receipt)
        assert all(len(line) <= 32 for line in document.text.splitlines())
        assert message in " ".join(document.text.split())
        assert document.kind is kind


def test_print_queue_persists_retry_and_cleans_only_safe_temp(tmp_path: Path) -> None:
    queue = PrintQueue(tmp_path / "queue")
    attempts: list[bytes] = []
    fail = {"value": True}

    def transport(payload: bytes) -> None:
        attempts.append(payload)
        if fail["value"]:
            raise OSError("Printer offline")

    service = PrinterService(queue, transport, printer_name="Thermal Test")
    document = build_receipt(
        DigitalReceipt(
            header=header("PULSA"),
            kind=ReceiptKind.PULSA,
            destination_label="NO HP",
            destination="081234567890",
            product_name="Pulsa 10.000",
            nominal=Decimal("10000"),
            service_fee=Decimal("2000"),
            total=Decimal("12000"),
        )
    )

    job = service.submit(document, document_no="NT-TEST-001", duplicate=True)
    stored = queue._read()
    assert stored[0].status == PrintStatus.FAILED.value
    assert stored[0].duplicate is True
    assert queue.payload(stored[0]) == document.escpos

    fail["value"] = False
    service.retry(job.id)
    assert queue._read()[0].status == PrintStatus.PRINTED.value
    assert len(attempts) == 2

    payload_path = queue.directory / stored[0].payload_file
    old = time.time() - 3600
    os.utime(payload_path, (old, old))
    assert queue.purge_temp_older_than(1800) == 1
    assert not payload_path.exists()


def test_print_queue_does_not_clean_pending_payload(tmp_path: Path) -> None:
    queue = PrintQueue(tmp_path / "queue")
    document = build_receipt(
        DigitalReceipt(
            header=header("DATA"),
            kind=ReceiptKind.DATA_PACKAGE,
            destination_label="NO HP",
            destination="081234567890",
            product_name="Paket Data",
            nominal=Decimal("30000"),
            service_fee=Decimal("0"),
            total=Decimal("30000"),
        )
    )
    job = queue.enqueue(document)
    path = queue.directory / job.payload_file
    old = time.time() - 3600
    os.utime(path, (old, old))

    assert queue.purge_temp_older_than(1800) == 0
    assert path.exists()
