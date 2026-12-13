"""Wallet service: customer registration, top-ups and balances."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts.models import (
    Customer,
    EntryType,
    LedgerEntry,
    VerificationLevel,
    Wallet,
)

# Money rules
CENT = Decimal("0.01")
MAX_DECIMAL_PLACES = 2
MAX_AMOUNT = Decimal("9999999999.99")  # the largest value a Numeric(12, 2) column holds

# Name of the database constraint that makes mobile numbers unique
MOBILE_UNIQUE_CONSTRAINT = "uq_customers_mobile_number"

# Effect of each entry type on (available, held): +1, -1 or 0 times the amount
ENTRY_EFFECTS: dict[EntryType, tuple[int, int]] = {
    EntryType.TOP_UP: (+1, 0),
    EntryType.HOLD: (-1, +1),
    EntryType.HOLD_RELEASE: (+1, -1),
    EntryType.CHARGE: (0, -1),
    EntryType.REFUND: (+1, 0),
    EntryType.FEE_INCOME: (+1, 0),
    EntryType.COMMISSION: (+1, 0),
}


class InvalidAmount(Exception):
    """The amount is not a valid money amount."""


class WalletNotFound(Exception):
    """There is no wallet with this id."""


class MobileNumberAlreadyRegistered(Exception):
    """A customer with this mobile number already exists."""


@dataclass(frozen=True)
class Balance:
    available: Decimal
    held: Decimal


def _to_cents(value: Decimal) -> Decimal:
    """Round to 2 decimal places, half-up."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _validate_amount(amount: object) -> Decimal:
    """Return the amount with exactly 2 decimals, or raise InvalidAmount."""
    if not isinstance(amount, Decimal):  # rejects float, int, str and bool
        raise InvalidAmount(f"Amount must be a Decimal, got {type(amount).__name__}.")
    if not amount.is_finite():
        raise InvalidAmount("Amount must be a finite number.")
    if amount <= 0:
        raise InvalidAmount("Amount must be greater than 0.")
    if amount > MAX_AMOUNT:
        raise InvalidAmount(f"Amount must not be greater than {MAX_AMOUNT}.")
    _, digits, exponent = amount.as_tuple()
    extra_places = -exponent - MAX_DECIMAL_PLACES
    if extra_places > 0 and any(digits[-extra_places:]):
        raise InvalidAmount("Amount must have at most 2 decimal places.")
    return amount.quantize(CENT)


def _require_wallet(session: Session, wallet_id: int) -> None:
    if session.get(Wallet, wallet_id) is None:
        raise WalletNotFound(f"Wallet {wallet_id} does not exist.")


def _violated_constraint(error: IntegrityError) -> str | None:
    """Name of the constraint behind a PostgreSQL error (psycopg2), if known."""
    diagnostics = getattr(error.orig, "diag", None)
    return getattr(diagnostics, "constraint_name", None)


def register_customer(session: Session, name: str, mobile_number: str) -> Customer:
    """Create a BASIC customer and their wallet. Only flushes, never commits."""
    customer = Customer(
        name=name,
        mobile_number=mobile_number,
        verification_level=VerificationLevel.BASIC,
    )
    try:
        # The savepoint keeps the session usable if the insert fails.
        with session.begin_nested():
            session.add(customer)
            session.flush()
    except IntegrityError as error:
        if _violated_constraint(error) == MOBILE_UNIQUE_CONSTRAINT:
            raise MobileNumberAlreadyRegistered(mobile_number) from error
        raise

    session.add(Wallet(customer_id=customer.id))
    session.flush()
    return customer


def top_up(
    session: Session, wallet_id: int, amount: Decimal, reference: str
) -> LedgerEntry:
    """Add money to a wallet with one TOP_UP ledger entry. Only flushes."""
    valid_amount = _validate_amount(amount)
    _require_wallet(session, wallet_id)

    entry = LedgerEntry(
        wallet_id=wallet_id,
        entry_type=EntryType.TOP_UP,
        amount=valid_amount,
        reference=reference,
    )
    session.add(entry)
    session.flush()
    return entry


def get_balance(session: Session, wallet_id: int) -> Balance:
    """Calculate the balances from the ledger. Nothing is stored."""
    _require_wallet(session, wallet_id)

    totals_per_type = session.execute(
        select(LedgerEntry.entry_type, func.sum(LedgerEntry.amount))
        .where(LedgerEntry.wallet_id == wallet_id)
        .group_by(LedgerEntry.entry_type)
    ).all()

    available = Decimal(0)
    held = Decimal(0)
    for entry_type, total in totals_per_type:
        available_effect, held_effect = ENTRY_EFFECTS[entry_type]
        available += available_effect * total
        held += held_effect * total

    return Balance(available=_to_cents(available), held=_to_cents(held))