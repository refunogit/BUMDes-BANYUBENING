"""Kalkulasi harga unit khusus sesuai PRD (bukan aturan baru)."""

from __future__ import annotations

from decimal import Decimal, ROUND_CEILING


def banner_price(
    length_m: Decimal | int | str,
    width_m: Decimal | int | str,
    *,
    design_fee: Decimal | int | str = Decimal("25000"),
    grommet_count: int = 0,
    grommet_fee: Decimal | int | str = Decimal("2000"),
    rate_per_m2: Decimal | int | str = Decimal("35000"),
) -> Decimal:
    length = length_m if isinstance(length_m, Decimal) else Decimal(str(length_m))
    width = width_m if isinstance(width_m, Decimal) else Decimal(str(width_m))
    design = design_fee if isinstance(design_fee, Decimal) else Decimal(str(design_fee))
    per_grommet = grommet_fee if isinstance(grommet_fee, Decimal) else Decimal(str(grommet_fee))
    rate = rate_per_m2 if isinstance(rate_per_m2, Decimal) else Decimal(str(rate_per_m2))
    if length < 0 or width < 0 or design < 0 or per_grommet < 0 or rate < 0 or grommet_count < 0:
        raise ValueError("Parameter harga banner tidak boleh negatif.")
    return (length * width * rate + design + per_grommet * grommet_count).quantize(Decimal("0.01"))


def pln_postpaid_total(
    bill_amount: Decimal | int | str,
    bank_admin: Decimal | int | str,
    service_fee: Decimal | int | str,
    penalty: Decimal | int | str = Decimal("0"),
) -> dict[str, Decimal]:
    bill = bill_amount if isinstance(bill_amount, Decimal) else Decimal(str(bill_amount))
    admin = bank_admin if isinstance(bank_admin, Decimal) else Decimal(str(bank_admin))
    service = service_fee if isinstance(service_fee, Decimal) else Decimal(str(service_fee))
    fine = penalty if isinstance(penalty, Decimal) else Decimal(str(penalty))
    raw_total = bill + admin + service + fine
    rounded = (raw_total / Decimal("500")).to_integral_value(rounding=ROUND_CEILING) * Decimal("500")
    revenue = service + (rounded - raw_total)
    return {
        "raw_total": raw_total.quantize(Decimal("0.01")),
        "rounded_total": rounded,
        "revenue": revenue.quantize(Decimal("0.01")),
        "gopay_deduction": (bill + admin).quantize(Decimal("0.01")),
    }


def digital_margin_price(
    nominal: Decimal | int | str,
    product_kind: str,
    *,
    configured_margin: Decimal | int | str | None = None,
) -> dict[str, Decimal]:
    base = nominal if isinstance(nominal, Decimal) else Decimal(str(nominal))
    if base < 0:
        raise ValueError("Nominal digital tidak boleh negatif.")
    kind = product_kind.upper()
    if configured_margin is not None:
        margin = (
            configured_margin
            if isinstance(configured_margin, Decimal)
            else Decimal(str(configured_margin))
        )
    elif kind in {"PULSA", "EWALLET", "PLN_PRABAYAR"}:
        margin = Decimal("2000")
    elif kind == "PAKET_DATA":
        margin = Decimal("0")
    else:
        margin = Decimal("0")
    if margin < 0:
        raise ValueError("Margin tidak boleh negatif.")
    return {
        "nominal": base.quantize(Decimal("0.01")),
        "margin": margin.quantize(Decimal("0.01")),
        "total": (base + margin).quantize(Decimal("0.01")),
    }