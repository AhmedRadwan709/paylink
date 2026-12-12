import datetime
from decimal import Decimal

import pytest

from app.fees.calculator import Promotion, calculate_commission, calculate_fee

PROMO_START = datetime.date(2026, 12, 1)
PROMO_END = datetime.date(2026, 12, 31)
INSIDE_PERIOD = datetime.date(2026, 12, 15)


def D(value: str) -> Decimal:
    """Build a Decimal from a string so no float is ever involved."""
    return Decimal(value)


@pytest.fixture
def electroco_promotion() -> Promotion:
    """Promotion for the biller ElectroCo, 2026-12-01 to 2026-12-31 inclusive."""
    return Promotion(biller="ElectroCo", start=PROMO_START, end=PROMO_END)


# ---------------------------------------------------------------------------
# 1. Fee is 0 for the promoted biller inside the period
# ---------------------------------------------------------------------------

def test_promoted_biller_inside_period_has_zero_fee(electroco_promotion):
    fee = calculate_fee(
        "electricity",
        D("350.00"),
        biller="ElectroCo",
        on_date=INSIDE_PERIOD,
        promotion=electroco_promotion,
    )
    assert fee == D("0.00")


def test_promoted_biller_inside_period_total_equals_the_bill_amount(
    electroco_promotion,
):
    amount = D("350.00")
    fee = calculate_fee(
        "electricity",
        amount,
        biller="ElectroCo",
        on_date=INSIDE_PERIOD,
        promotion=electroco_promotion,
    )
    assert amount + fee == D("350.00")


# ---------------------------------------------------------------------------
# 2. Start and end dates are inclusive
# ---------------------------------------------------------------------------

def test_fee_is_zero_on_the_start_date_of_the_promotion(electroco_promotion):
    fee = calculate_fee(
        "electricity",
        D("350.00"),
        biller="ElectroCo",
        on_date=PROMO_START,
        promotion=electroco_promotion,
    )
    assert fee == D("0.00")


def test_fee_is_zero_on_the_end_date_of_the_promotion(electroco_promotion):
    fee = calculate_fee(
        "electricity",
        D("350.00"),
        biller="ElectroCo",
        on_date=PROMO_END,
        promotion=electroco_promotion,
    )
    assert fee == D("0.00")


# ---------------------------------------------------------------------------
# 3. Day before the start and day after the end: normal fee
# ---------------------------------------------------------------------------

def test_normal_fee_applies_the_day_before_the_promotion_starts(
    electroco_promotion,
):
    fee = calculate_fee(
        "electricity",
        D("350.00"),
        biller="ElectroCo",
        on_date=datetime.date(2026, 11, 30),
        promotion=electroco_promotion,
    )
    assert fee == D("2.50")


def test_normal_fee_applies_the_day_after_the_promotion_ends(electroco_promotion):
    fee = calculate_fee(
        "electricity",
        D("350.00"),
        biller="ElectroCo",
        on_date=datetime.date(2027, 1, 1),
        promotion=electroco_promotion,
    )
    assert fee == D("2.50")


# ---------------------------------------------------------------------------
# 4. A different biller inside the period pays the normal fee
# ---------------------------------------------------------------------------

def test_other_biller_inside_period_still_pays_the_normal_fee(electroco_promotion):
    fee = calculate_fee(
        "water",
        D("120.00"),
        biller="AquaCo",
        on_date=INSIDE_PERIOD,
        promotion=electroco_promotion,
    )
    assert fee == D("2.50")


# ---------------------------------------------------------------------------
# 5. No promotion given: normal fee
# ---------------------------------------------------------------------------

def test_without_a_promotion_the_normal_fee_applies_even_for_electroco():
    fee = calculate_fee(
        "electricity",
        D("350.00"),
        biller="ElectroCo",
        on_date=INSIDE_PERIOD,
        promotion=None,
    )
    assert fee == D("2.50")


# ---------------------------------------------------------------------------
# 6. Commission on the promotion fee is 0
# ---------------------------------------------------------------------------

def test_commission_on_the_promotion_fee_is_zero(electroco_promotion):
    fee = calculate_fee(
        "electricity",
        D("350.00"),
        biller="ElectroCo",
        on_date=INSIDE_PERIOD,
        promotion=electroco_promotion,
    )
    assert calculate_commission(fee) == D("0.00")


# ---------------------------------------------------------------------------
# 7. The promotion fee is still a Decimal with exactly 2 decimal places
# ---------------------------------------------------------------------------

def test_promotion_fee_is_a_decimal_with_exactly_two_decimal_places(
    electroco_promotion,
):
    fee = calculate_fee(
        "electricity",
        D("350.00"),
        biller="ElectroCo",
        on_date=INSIDE_PERIOD,
        promotion=electroco_promotion,
    )
    assert isinstance(fee, Decimal)
    assert fee.as_tuple().exponent == -2


# ---------------------------------------------------------------------------
# 8. Promotion given but biller or date unknown: normal fee (safe default)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "biller, on_date",
    [
        (None, INSIDE_PERIOD),
        ("ElectroCo", None),
        (None, None),
    ],
)
def test_promotion_needs_both_biller_and_date_otherwise_normal_fee(
    electroco_promotion, biller, on_date
):
    fee = calculate_fee(
        "electricity",
        D("350.00"),
        biller=biller,
        on_date=on_date,
        promotion=electroco_promotion,
    )
    assert fee == D("2.50")