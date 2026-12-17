"""Struk ESC/POS 58 mm (32 kolom) untuk enam keluarga transaksi.

File ini hanya membentuk byte printer dan representasi teks untuk pratinjau/tes.
Antrean lokal, retry, dan temp dikelola terpisah agar tidak menyentuh draf Hot Exit.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
from enum import Enum
from typing import Any

WIDTH = 32

ESC = b"\x1b"
GS = b"\x1d"
INIT = ESC + b"@"
ALIGN_LEFT = ESC + b"a\x00"
ALIGN_CENTER = ESC + b"a\x01"
BOLD_ON = ESC + b"E\x01"
BOLD_OFF = ESC + b"E\x00"
SIZE_NORMAL = GS + b"!\x00"
SIZE_DOUBLE_HEIGHT = GS + b"!\x01"
SIZE_DOUBLE = GS + b"!\x11"
FEED_AND_CUT = b"\n\n\n\n" + GS + b"V\x00"


def rupiah(value: Decimal | int | float | str) -> str:
    amount = value if isinstance(value, Decimal) else Decimal(str(value))
    rounded = amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return f"Rp {int(rounded):,}".replace(",", ".")


def wrap_line(text: str, width: int = WIDTH) -> list[str]:
    normalized = " ".join(str(text).split())
    if not normalized:
        return [""]
    return textwrap.wrap(
        normalized,
        width=width,
        break_long_words=True,
        break_on_hyphens=False,
        replace_whitespace=False,
        drop_whitespace=True,
    ) or [""]


def two_columns(left: str, right: str, width: int = WIDTH) -> list[str]:
    right = str(right)
    available = width - len(right) - 1
    if available < 8:
        return [*wrap_line(left), right.rjust(width)]
    left_lines = wrap_line(left, available)
    lines = [left_lines[0].ljust(available) + " " + right]
    lines.extend(line.ljust(width) for line in left_lines[1:])
    return lines


def center(text: str, width: int = WIDTH) -> str:
    return text[:width].center(width)


def dashed(width: int = WIDTH) -> str:
    return "-" * width


class ReceiptKind(str, Enum):
    SALE = "PENJUALAN"
    PLN_POSTPAID = "TAGIHAN_LISTRIK"
    PLN_TOKEN = "TOKEN_LISTRIK"
    PULSA = "PULSA"
    DATA_PACKAGE = "PAKET_DATA"
    EWALLET = "EWALLET"


@dataclass(frozen=True, slots=True)
class ReceiptHeader:
    store_name: str = "BUMDES BANYU BENING"
    address: str = ""
    phone: str = ""
    transaction_no: str = ""
    transaction_at: datetime | None = None
    cashier_name: str = ""
    duplicate: bool = False


@dataclass(frozen=True, slots=True)
class SaleReceiptItem:
    name: str
    quantity: Decimal
    unit_name: str
    unit_price: Decimal
    line_total: Decimal
    discount_amount: Decimal = Decimal("0")


@dataclass(frozen=True, slots=True)
class SaleReceipt:
    header: ReceiptHeader
    items: tuple[SaleReceiptItem, ...]
    subtotal: Decimal
    discount_total: Decimal
    total: Decimal
    payment_method: str
    paid_amount: Decimal
    change_amount: Decimal
    return_policy: str = "Barang yang sudah dibeli dapat ditukar sesuai kebijakan BUMDes."
    thank_you: str = "Terima kasih atas kunjungan Anda."


@dataclass(frozen=True, slots=True)
class PlnPostpaidReceipt:
    header: ReceiptHeader
    customer_id: str
    customer_name: str
    tariff_power: str
    bill_amount: Decimal
    usage: str
    period: str
    bank_admin: Decimal
    service_fee: Decimal
    penalty: Decimal
    rounded_total: Decimal
    thank_you: str = "Terima kasih."


@dataclass(frozen=True, slots=True)
class TokenReceipt:
    header: ReceiptHeader
    customer_id: str
    customer_name: str
    tariff_power: str
    nominal: Decimal
    service_fee: Decimal
    total: Decimal
    token: str
    thank_you: str = "Terima kasih."


@dataclass(frozen=True, slots=True)
class DigitalReceipt:
    header: ReceiptHeader
    kind: ReceiptKind
    destination_label: str
    destination: str
    product_name: str
    nominal: Decimal
    service_fee: Decimal
    total: Decimal
    thank_you: str = "Terima kasih."


@dataclass(frozen=True, slots=True)
class ReceiptDocument:
    kind: ReceiptKind
    text: str
    escpos: bytes


class _Builder:
    def __init__(self) -> None:
        self._text: list[str] = []
        self._bytes = bytearray(INIT)

    def raw(self, text: str = "", command: bytes = b"") -> None:
        self._text.append(text)
        self._bytes.extend(command)
        self._bytes.extend(text.encode("cp437", errors="replace") + b"\n")

    def line(self, text: str = "") -> None:
        for part in wrap_line(text):
            self.raw(part)

    def center(self, text: str, *, bold: bool = False, double: bool = False) -> None:
        command = ALIGN_CENTER
        if bold:
            command += BOLD_ON
        if double:
            command += SIZE_DOUBLE_HEIGHT
        for part in wrap_line(text):
            self.raw(center(part), command)
            command = b""
        if double:
            self._bytes.extend(SIZE_NORMAL)
        if bold:
            self._bytes.extend(BOLD_OFF)

    def columns(self, left: str, right: str) -> None:
        for part in two_columns(left, right):
            self.raw(part)

    def total(self, label: str, amount: Decimal) -> None:
        value = rupiah(amount)
        text = f"{label} {value}"
        self._text.append(center(text))
        self._bytes.extend(
            ALIGN_CENTER
            + BOLD_ON
            + SIZE_DOUBLE
            + text.encode("cp437", errors="replace")
            + b"\n"
            + SIZE_NORMAL
            + BOLD_OFF
            + ALIGN_LEFT
        )

    def finish(self) -> bytes:
        self._bytes.extend(FEED_AND_CUT)
        return bytes(self._bytes)

    @property
    def text(self) -> str:
        return "\n".join(self._text) + "\n"


def _append_header(builder: _Builder, header: ReceiptHeader) -> None:
    builder.center(header.store_name, bold=True)
    if header.address:
        for line in wrap_line(header.address):
            builder.center(line)
    if header.phone:
        builder.center(header.phone)
    builder.line(dashed())
    if header.duplicate:
        builder.center("DUPLIKAT", bold=True)
    if header.transaction_no:
        builder.line(f"No TRX: {header.transaction_no}")
    if header.transaction_at:
        builder.line(header.transaction_at.strftime("%d-%m-%Y %H:%M"))
        builder.line(f"Ksr : {header.cashier_name}")
        builder.line(header.transaction_at.strftime("%H:%M:%S"))
    builder.line(dashed())


def _digital_confirmation(kind: ReceiptKind) -> str:
    if kind is ReceiptKind.PULSA:
        return "Mohon konfirmasi jika pulsa telah masuk"
    if kind is ReceiptKind.DATA_PACKAGE:
        return "Mohon konfirmasi jika paket telah masuk"
    return "Mohon konfirmasi jika saldo telah masuk"


def build_receipt(receipt: Any) -> ReceiptDocument:
    builder = _Builder()
    if isinstance(receipt, SaleReceipt):
        kind = ReceiptKind.SALE
        _append_header(builder, receipt.header)
        for item in receipt.items:
            for line in wrap_line(item.name):
                builder.line(line)
            builder.columns(
                f"{item.quantity.normalize()} {item.unit_name} x {rupiah(item.unit_price)}",
                rupiah(item.line_total),
            )
            if item.discount_amount:
                builder.line(f"  Diskon: -{rupiah(item.discount_amount)}")
        builder.line(dashed())
        builder.columns("Subtotal", rupiah(receipt.subtotal))
        if receipt.discount_total:
            builder.columns("Diskon", f"-{rupiah(receipt.discount_total)}")
        builder.line("Kebijakan retur:")
        for line in wrap_line(receipt.return_policy, 30):
            builder.line(line)
        builder.total("TOTAL", receipt.total)
        builder.line(f"Bayar: {receipt.payment_method}")
        builder.columns("Tunai/diterima", rupiah(receipt.paid_amount))
        builder.columns("Kembali", rupiah(receipt.change_amount))
        builder.line(dashed())
        builder.center(receipt.thank_you)
    elif isinstance(receipt, PlnPostpaidReceipt):
        kind = ReceiptKind.PLN_POSTPAID
        _append_header(builder, receipt.header)
        fields = (
            ("IDPEL", receipt.customer_id),
            ("NAMA", receipt.customer_name),
            ("TRF/DAYA", receipt.tariff_power),
            ("TAGIHAN", rupiah(receipt.bill_amount)),
            ("PEMAKAIAN", receipt.usage),
            ("BL/TH", receipt.period),
            ("ADM BANK", rupiah(receipt.bank_admin)),
            ("BIAYA LYN", rupiah(receipt.service_fee)),
            ("DENDA", rupiah(receipt.penalty)),
        )
        for label, value in fields:
            builder.columns(label, value)
        builder.total("TOTAL BAYAR", receipt.rounded_total)
        builder.center("(dibulatkan ke kelipatan Rp500)")
        builder.line(dashed())
        builder.line("Hubungi PLN 123 untuk informasi tagihan.")
        builder.line("Bukti pembayaran loket BUMDes Banyu Bening")
        builder.center(receipt.thank_you)
    elif isinstance(receipt, TokenReceipt):
        kind = ReceiptKind.PLN_TOKEN
        _append_header(builder, receipt.header)
        for label, value in (
            ("IDPEL", receipt.customer_id),
            ("NAMA", receipt.customer_name),
            ("TRF/DAYA", receipt.tariff_power),
            ("NOMINAL", rupiah(receipt.nominal)),
            ("BIAYA LYN", rupiah(receipt.service_fee)),
        ):
            builder.columns(label, value)
        builder.total("TOTAL BAYAR", receipt.total)
        builder.center("--- TOKEN ---")
        digits = "".join(character for character in receipt.token if character.isdigit())
        if len(digits) != 20:
            raise ValueError("Token listrik harus 20 digit.")
        grouped = " ".join(digits[index : index + 4] for index in range(0, 20, 4))
        # Tinggi ganda, lebar normal, 24 karakter termasuk spasi dalam satu baris.
        builder._text.append(center(grouped))
        builder._bytes.extend(
            ALIGN_CENTER
            + SIZE_DOUBLE_HEIGHT
            + grouped.encode("ascii")
            + b"\n"
            + SIZE_NORMAL
            + ALIGN_LEFT
        )
        builder.line(dashed())
        builder.line("Token berlaku sesuai ketentuan PLN.")
        builder.line("Bukti pembayaran loket BUMDes Banyu Bening")
        builder.center(receipt.thank_you)
    elif isinstance(receipt, DigitalReceipt):
        kind = receipt.kind
        if kind not in {ReceiptKind.PULSA, ReceiptKind.DATA_PACKAGE, ReceiptKind.EWALLET}:
            raise ValueError("Jenis struk digital tidak valid.")
        _append_header(builder, receipt.header)
        title = {
            ReceiptKind.PULSA: "PULSA",
            ReceiptKind.DATA_PACKAGE: "PAKET DATA",
            ReceiptKind.EWALLET: "TOP UP E-WALLET",
        }[kind]
        builder.center(title, bold=True)
        builder.columns(receipt.destination_label, receipt.destination)
        for line in wrap_line(receipt.product_name):
            builder.line(line)
        builder.columns("NOMINAL", rupiah(receipt.nominal))
        builder.columns("BIAYA LYN", rupiah(receipt.service_fee))
        builder.total("TOTAL BAYAR", receipt.total)
        builder.line(dashed())
        builder.center(_digital_confirmation(kind))
        builder.center(receipt.thank_you)
    else:
        raise TypeError("Tipe struk tidak dikenali.")

    return ReceiptDocument(kind=kind, text=builder.text, escpos=builder.finish())


def round_up_500(value: Decimal | int | float | str) -> Decimal:
    amount = value if isinstance(value, Decimal) else Decimal(str(value))
    return (amount / Decimal("500")).to_integral_value(rounding=ROUND_CEILING) * Decimal("500")