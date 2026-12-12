import datetime
from abc import ABC, abstractmethod
from dataclasses import dataclass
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

# Promotion: the fee charged to the promoted biller during the promotion period
PROMOTION_FEE = Decimal("0.00")

# Agent commission: share of the (already rounded) service fee
COMMISSION_RATE = Decimal("0.40")

# Money precision: 2 decimal places
CENT = Decimal("0.01")


@dataclass(frozen=True)
class Promotion:
    """A fee-free period for one biller. Start and end dates are inclusive."""

    biller: str
    start: datetime.date
    end: datetime.date


class FeeStrategy(ABC):
    """Common base: every fee rule turns an amount into a raw (unrounded) fee."""

    @abstractmethod
    def calculate(self, amount: Decimal) -> Decimal:
        """Return the fee for this amount, before rounding."""


class FixedFee(FeeStrategy):
    """The same fee for every amount."""

    def __init__(self, fee: Decimal) -> None:
        self.fee = fee

    def calculate(self, amount: Decimal) -> Decimal:
        return self.fee


class PercentageFeeWithMinimum(FeeStrategy):
    """A percentage of the amount, but never less than a minimum fee."""

    def __init__(self, rate: Decimal, minimum: Decimal) -> None:
        self.rate = rate
        self.minimum = minimum

    def calculate(self, amount: Decimal) -> Decimal:
        return max(amount * self.rate, self.minimum)


class TieredFee(FeeStrategy):
    """A low fee up to and including a threshold, a high fee above it."""

    def __init__(
        self, threshold: Decimal, low_fee: Decimal, high_fee: Decimal
    ) -> None:
        self.threshold = threshold
        self.low_fee = low_fee
        self.high_fee = high_fee

    def calculate(self, amount: Decimal) -> Decimal:
        if amount <= self.threshold:
            return self.low_fee
        return self.high_fee


# Service type -> fee rule. To add a service, add one line here.
FEE_STRATEGIES: dict[str, FeeStrategy] = {
    "electricity": FixedFee(ELECTRICITY_WATER_FEE),
    "water": FixedFee(ELECTRICITY_WATER_FEE),
    "mobile_topup": PercentageFeeWithMinimum(MOBILE_TOPUP_RATE, MOBILE_TOPUP_MIN_FEE),
    "internet": TieredFee(INTERNET_THRESHOLD, INTERNET_LOW_FEE, INTERNET_HIGH_FEE),
}


def _to_cents(value: Decimal) -> Decimal:
    """Round to 2 decimal places, half-up. The only place rounding happens."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _promotion_applies(
    promotion: Promotion | None,
    biller: str | None,
    on_date: datetime.date | None,
) -> bool:
    """True only if we can prove the promotion covers this biller and date."""
    if promotion is None or biller is None or on_date is None:
        return False
    return biller == promotion.biller and promotion.start <= on_date <= promotion.end


def calculate_fee(
    service_type: str,
    amount: Decimal,
    *,
    biller: str | None = None,
    on_date: datetime.date | None = None,
    promotion: Promotion | None = None,
) -> Decimal:
    """Return the service fee for a bill payment, rounded to 2 decimals."""
    strategy = FEE_STRATEGIES.get(service_type)
    if strategy is None:
        raise ValueError(f"Unknown service type: {service_type!r}")
    if _promotion_applies(promotion, biller, on_date):
        fee = PROMOTION_FEE
    else:
        fee = strategy.calculate(amount)
    return _to_cents(fee)


def calculate_commission(fee: Decimal) -> Decimal:
    """Return the agent commission for a fee, rounded to 2 decimals."""
    return _to_cents(fee * COMMISSION_RATE)