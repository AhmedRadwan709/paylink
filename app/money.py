"""Shared money helpers: every amount in PayLink has exactly 2 decimal places."""

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def to_cents(value: Decimal) -> Decimal:
    """Round to 2 decimal places, half-up. The only rounding rule in PayLink."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)