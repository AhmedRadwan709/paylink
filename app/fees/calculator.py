from decimal import ROUND_HALF_UP, Decimal

# Electricity and water: one fixed fee
ELECTRICITY_WATER_FEE = Decimal("2.50")

# Mobile top-up: percentage of the amount, with a minimum fee
MOBILE_TOPUP_RATE = Decimal("0.015")
MOBILE_TOPUP_MIN_FEE = Decimal("1.00")

# Internet: two fee levels, split at the threshold (inclusive for the low fee)
INTERNET_THRESHOLD = Decimal("200.00")
INTERNET_LOW_FEE = Decimal("2.00")
INTERNET_HIGH_FEE = Decimal("4.00")

# Agent commission: share of the (already rounded) service fee
COMMISSION_RATE = Decimal("0.40")

# Money precision: 2 decimal places
CENT = Decimal("0.01")


def _to_cents(value: Decimal) -> Decimal:
    """Round to 2 decimal places, half-up."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_fee(service_type: str, amount: Decimal) -> Decimal:
    """Return the service fee for a bill payment, rounded to 2 decimals."""
    if service_type in ("electricity", "water"):
        fee = ELECTRICITY_WATER_FEE
    elif service_type == "mobile_topup":
        fee = max(amount * MOBILE_TOPUP_RATE, MOBILE_TOPUP_MIN_FEE)
    elif service_type == "internet":
        if amount <= INTERNET_THRESHOLD:
            fee = INTERNET_LOW_FEE
        else:
            fee = INTERNET_HIGH_FEE
    else:
        raise ValueError(f"Unknown service type: {service_type!r}")
    return _to_cents(fee)


def calculate_commission(fee: Decimal) -> Decimal:
    """Return the agent commission for a fee, rounded to 2 decimals."""
    return _to_cents(fee * COMMISSION_RATE)