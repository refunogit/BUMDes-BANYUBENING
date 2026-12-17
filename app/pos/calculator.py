"""Kalkulator kasir dan diskon manual dengan aritmetika Decimal.

Tidak memakai eval; ekspresi hanya boleh berisi operator aritmetika dasar.
"""

from __future__ import annotations

import ast
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum

CENT = Decimal("0.01")


def money(value: Decimal | int | float | str) -> Decimal:
    result = value if isinstance(value, Decimal) else Decimal(str(value))
    if not result.is_finite():
        raise ValueError("Angka uang harus finite.")
    return result.quantize(CENT, rounding=ROUND_HALF_UP)


class DiscountType(str, Enum):
    NOMINAL = "NOMINAL"
    PERCENT = "PERCENT"


def discount_amount(
    base: Decimal | int | float | str,
    discount_type: DiscountType | str,
    value: Decimal | int | float | str,
) -> Decimal:
    base_money = money(base)
    discount_value = money(value)
    if discount_value < 0:
        raise ValueError("Diskon tidak boleh negatif.")
    kind = DiscountType(discount_type)
    if kind is DiscountType.PERCENT:
        if discount_value > 100:
            raise ValueError("Diskon persen tidak boleh melebihi 100%.")
        result = money(base_money * discount_value / Decimal("100"))
    else:
        result = discount_value
    if result > base_money:
        raise ValueError("Diskon tidak boleh melebihi nilai dasar.")
    return result


def margin_amount(price: Decimal | int | float | str, hpp: Decimal | int | float | str) -> Decimal:
    return money(money(price) - money(hpp))


def margin_ratio(price: Decimal | int | float | str, hpp: Decimal | int | float | str) -> Decimal:
    price_money = money(price)
    if price_money == 0:
        return Decimal("0.00")
    return (margin_amount(price_money, hpp) / price_money * Decimal("100")).quantize(
        CENT,
        rounding=ROUND_HALF_UP,
    )


class _SafeArithmetic(ast.NodeVisitor):
    def visit_Expression(self, node: ast.Expression) -> Decimal:
        return self.visit(node.body)

    def visit_Constant(self, node: ast.Constant) -> Decimal:
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Ekspresi hanya boleh berisi angka.")
        return Decimal(str(node.value))

    def visit_UnaryOp(self, node: ast.UnaryOp) -> Decimal:
        if isinstance(node.op, ast.UAdd):
            return self.visit(node.operand)
        if isinstance(node.op, ast.USub):
            return -self.visit(node.operand)
        raise ValueError("Operator tidak diizinkan.")

    def visit_BinOp(self, node: ast.BinOp) -> Decimal:
        left = self.visit(node.left)
        right = self.visit(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ValueError("Pembagian dengan nol tidak diizinkan.")
            return left / right
        raise ValueError("Operator tidak diizinkan.")

    def generic_visit(self, node: ast.AST) -> Decimal:
        raise ValueError("Ekspresi tidak diizinkan.")


def evaluate_expression(expression: str) -> Decimal:
    """Evaluasi +,-,*,/,kurung tanpa fungsi, nama, atau pangkat."""
    if len(expression) > 200:
        raise ValueError("Ekspresi terlalu panjang.")
    try:
        parsed = ast.parse(expression, mode="eval")
        return money(_SafeArithmetic().visit(parsed))
    except (SyntaxError, ValueError) as exc:
        if isinstance(exc, ValueError):
            raise
        raise ValueError("Ekspresi kalkulator tidak valid.") from exc