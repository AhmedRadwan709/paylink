from decimal import Decimal

import pytest

from app.fees.calculator import calculate_commission, calculate_fee


def D(value: str) -> Decimal:
    """Build a Decimal from a string so no float is ever involved."""
    return Decimal(value)


# ---------------------------------------------------------------------------
# calculate_fee: electricity and water (fixed 2.50 EGP)
# ---------------------------------------------------------------------------

def test_electricity_fee_is_fixed_2_50():
    assert calculate_fee("electricity", D("350.00")) == D("2.50")


def test_electricity_total_is_amount_plus_fee():
    amount = D("350.00")
    assert amount + calculate_fee("electricity", amount) == D("352.50")


def test_water_fee_is_fixed_2_50():
    assert calculate_fee("water", D("120.00")) == D("2.50")


@pytest.mark.parametrize("service_type", ["electricity", "water"])
@pytest.mark.parametrize("amount", [D("5.00"), D("120.00"), D("5000.00")])
def test_electricity_and_water_fee_does_not_depend_on_amount(service_type, amount):
    assert calculate_fee(service_type, amount) == D("2.50")


# ---------------------------------------------------------------------------
# calculate_fee: mobile top-up (1.5%, minimum 1.00 EGP)
# ---------------------------------------------------------------------------

def test_mobile_topup_100_charges_1_5_percent_which_is_1_50():
    assert calculate_fee("mobile_topup", D("100.00")) == D("1.50")


def test_mobile_topup_50_is_raised_to_minimum_fee_of_1_00_because_0_75_is_below_it():
    assert calculate_fee("mobile_topup", D("50.00")) == D("1.00")


def test_mobile_topup_5_pays_minimum_fee_of_1_00():
    assert calculate_fee("mobile_topup", D("5.00")) == D("1.00")


def test_mobile_topup_fee_rounds_half_up_not_half_even():
    # 103.00 * 1.5% = 1.545 exactly -> half-up gives 1.55 (half-even would give 1.54)
    assert calculate_fee("mobile_topup", D("103.00")) == D("1.55")


def test_mobile_topup_fee_rounds_down_below_half():
    # 100.30 * 1.5% = 1.5045 -> 1.50
    assert calculate_fee("mobile_topup", D("100.30")) == D("1.50")


# ---------------------------------------------------------------------------
# calculate_fee: internet (2.00 up to and including 200.00, 4.00 above)
# ---------------------------------------------------------------------------

def test_internet_150_is_below_threshold_and_costs_2_00():
    assert calculate_fee("internet", D("150.00")) == D("2.00")


def test_internet_exactly_200_00_is_inclusive_and_costs_2_00():
    assert calculate_fee("internet", D("200.00")) == D("2.00")


def test_internet_200_01_is_just_above_threshold_and_costs_4_00():
    assert calculate_fee("internet", D("200.01")) == D("4.00")


# ---------------------------------------------------------------------------
# calculate_fee: result type, precision and invalid input
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "service_type, amount",
    [
        ("electricity", D("350.00")),
        ("water", D("120.00")),
        ("mobile_topup", D("100.00")),
        ("mobile_topup", D("103.00")),
        ("internet", D("200.01")),
    ],
)
def test_fee_is_a_decimal_with_exactly_two_decimal_places(service_type, amount):
    fee = calculate_fee(service_type, amount)
    assert isinstance(fee, Decimal)
    assert fee.as_tuple().exponent == -2


def test_unknown_service_type_raises_value_error():
    with pytest.raises(ValueError):
        calculate_fee("gas", D("100.00"))


# ---------------------------------------------------------------------------
# calculate_commission (40% of the already-rounded fee)
# ---------------------------------------------------------------------------

def test_commission_on_fee_2_50_is_1_00():
    assert calculate_commission(D("2.50")) == D("1.00")


def test_commission_on_fee_1_50_is_0_60():
    assert calculate_commission(D("1.50")) == D("0.60")


def test_commission_on_minimum_fee_1_00_is_0_40():
    assert calculate_commission(D("1.00")) == D("0.40")


def test_commission_on_fee_2_00_is_0_80():
    assert calculate_commission(D("2.00")) == D("0.80")


def test_commission_on_fee_4_00_is_1_60():
    assert calculate_commission(D("4.00")) == D("1.60")


def test_commission_rounds_half_up_to_two_decimals():
    # 1.52 * 40% = 0.608 -> 0.61
    assert calculate_commission(D("1.52")) == D("0.61")


def test_commission_rounds_down_below_half():
    # 1.51 * 40% = 0.604 -> 0.60
    assert calculate_commission(D("1.51")) == D("0.60")


def test_commission_on_zero_fee_is_zero():
    assert calculate_commission(D("0.00")) == D("0.00")


def test_commission_is_a_decimal_with_exactly_two_decimal_places():
    commission = calculate_commission(D("2.50"))
    assert isinstance(commission, Decimal)
    assert commission.as_tuple().exponent == -2