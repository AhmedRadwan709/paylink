"""Wallet service: customer registration, top-ups, balances and holds."""

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts.models import (
    Customer,
    EntryType,
    Hold,
    HoldStatus,
    LedgerEntry,
    VerificationLevel,
    Wallet,
)
from app.fees.calculator import calculate_commission
from app.money import CENT, to_cents

# Money rules
MAX_DECIMAL_PLACES = 2
MAX_AMOUNT = Decimal("9999999999.99")  # the largest value a Numeric(12, 2) column holds

# Names of the database constraints we react to
MOBILE_UNIQUE_CONSTRAINT = "uq_customers_mobile_number"
HOLD_REFERENCE_UNIQUE_CONSTRAINT = "uq_holds_payment_reference"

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


class InsufficientFunds(Exception):
    """The available balance is smaller than the amount to hold."""


class PaymentReferenceConflict(Exception):
    """The payment reference is already used with another wallet or amount."""


class InvalidHoldState(Exception):
    """The hold is in a state that does not allow this operation."""


class HoldNotFound(Exception):
    """There is no hold with this payment reference."""


@dataclass(frozen=True)
class Balance:
    available: Decimal
    held: Decimal


# ---------------------------------------------------------------------------
# Validation and lookup helpers
# ---------------------------------------------------------------------------

def _validate_money(value: object, *, allow_zero: bool) -> Decimal:
    """Return the value with exactly 2 decimals, or raise InvalidAmount."""
    if not isinstance(value, Decimal):  # rejects float, int, str and bool
        raise InvalidAmount(f"Amount must be a Decimal, got {type(value).__name__}.")
    if not value.is_finite():
        raise InvalidAmount("Amount must be a finite number.")
    if value < 0 or (value == 0 and not allow_zero):
        minimum = "0 or more" if allow_zero else "greater than 0"
        raise InvalidAmount(f"Amount must be {minimum}.")
    if value > MAX_AMOUNT:
        raise InvalidAmount(f"Amount must not be greater than {MAX_AMOUNT}.")
    _, digits, exponent = value.as_tuple()
    extra_places = -exponent - MAX_DECIMAL_PLACES
    if extra_places > 0 and any(digits[-extra_places:]):
        raise InvalidAmount("Amount must have at most 2 decimal places.")
    return value.quantize(CENT)


def _validate_amount(amount: object) -> Decimal:
    """An amount to move: greater than 0."""
    return _validate_money(amount, allow_zero=False)


def _validate_fee(fee: object) -> Decimal:
    """A fee: 0 or more (0 is allowed, for example during a promotion)."""
    return _validate_money(fee, allow_zero=True)


def _require_wallet(session: Session, wallet_id: int) -> None:
    if session.get(Wallet, wallet_id) is None:
        raise WalletNotFound(f"Wallet {wallet_id} does not exist.")


def _lock_wallet(session: Session, wallet_id: int) -> None:
    """Lock the wallet row (FOR NO KEY UPDATE) until the transaction ends.

    A second transaction that locks the same wallet waits here, and then sees
    everything the first one committed.
    """
    locked = session.scalars(
        select(Wallet)
        .where(Wallet.id == wallet_id)
        .with_for_update(key_share=True)
        .execution_options(populate_existing=True)
    ).one_or_none()
    if locked is None:
        raise WalletNotFound(f"Wallet {wallet_id} does not exist.")


def _require_agent_wallet(session: Session, wallet_id: int) -> None:
    wallet = session.get(Wallet, wallet_id)
    if wallet is None or wallet.agent_id is None:
        raise WalletNotFound(
            f"Wallet {wallet_id} does not exist or does not belong to an agent."
        )


def _violated_constraint(error: IntegrityError) -> str | None:
    """Name of the constraint behind a PostgreSQL error (psycopg2), if known."""
    diagnostics = getattr(error.orig, "diag", None)
    return getattr(diagnostics, "constraint_name", None)


def _find_hold(
    session: Session, payment_reference: str, *, lock: bool = False
) -> Hold | None:
    """Find a hold by payment reference, optionally locking its row."""
    statement = select(Hold).where(Hold.payment_reference == payment_reference)
    if lock:
        # populate_existing: reload the row even if this session already has it,
        # so the status is the one committed by whoever held the lock before us.
        statement = statement.with_for_update(key_share=True).execution_options(
            populate_existing=True
        )
    return session.scalars(statement).one_or_none()


def _require_hold(session: Session, payment_reference: str) -> Hold:
    """Find a hold and lock its row (FOR NO KEY UPDATE) until the transaction ends."""
    found = _find_hold(session, payment_reference, lock=True)
    if found is None:
        raise HoldNotFound(f"No hold with payment reference {payment_reference!r}.")
    return found


def _replay_or_conflict(existing: Hold, wallet_id: int, amount: Decimal) -> Hold:
    """Same reference, wallet and amount = the same request again."""
    if existing.wallet_id == wallet_id and existing.amount == amount:
        return existing
    raise PaymentReferenceConflict(
        f"Payment reference {existing.payment_reference!r} is already used "
        "by a hold with another wallet or amount."
    )


def _add_entry(
    session: Session,
    wallet_id: int,
    entry_type: EntryType,
    amount: Decimal,
    linked_hold: Hold,
) -> None:
    """Add a ledger entry linked to a hold. An amount of 0 writes nothing."""
    if amount > 0:
        session.add(
            LedgerEntry(
                wallet_id=wallet_id,
                hold_id=linked_hold.id,
                entry_type=entry_type,
                amount=amount,
                payment_reference=linked_hold.payment_reference,
            )
        )


# ---------------------------------------------------------------------------
# Accounts and balances
# ---------------------------------------------------------------------------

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


def get_system_wallet(session: Session) -> Wallet:
    """Return the one wallet that has no customer and no agent."""
    wallets = session.scalars(
        select(Wallet).where(Wallet.customer_id.is_(None), Wallet.agent_id.is_(None))
    ).all()
    if len(wallets) != 1:
        raise RuntimeError(
            f"Expected exactly one system wallet, found {len(wallets)}. "
            "Did you run 'alembic upgrade head'?"
        )
    return wallets[0]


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

    return Balance(available=to_cents(available), held=to_cents(held))


def get_history(session: Session, wallet_id: int) -> list[LedgerEntry]:
    """Return the ledger entries of a wallet, newest first."""
    _require_wallet(session, wallet_id)
    return list(
        session.scalars(
            select(LedgerEntry)
            .where(LedgerEntry.wallet_id == wallet_id)
            .order_by(LedgerEntry.created_at.desc(), LedgerEntry.id.desc())
        )
    )


# ---------------------------------------------------------------------------
# Holds: hold, charge, release
# ---------------------------------------------------------------------------

def hold(
    session: Session, wallet_id: int, amount: Decimal, payment_reference: str
) -> Hold:
    """Hold the full total of a payment. Only flushes, never commits."""
    valid_amount = _validate_amount(amount)
    # Lock first: a second hold on this wallet waits here until we commit, then
    # sees our new balance. This is what keeps available from going negative.
    _lock_wallet(session, wallet_id)

    # Idempotency comes before the funds check: a replay must work even when
    # the balance has changed since the first request.
    existing = _find_hold(session, payment_reference)
    if existing is not None:
        return _replay_or_conflict(existing, wallet_id, valid_amount)

    if get_balance(session, wallet_id).available < valid_amount:
        raise InsufficientFunds(
            f"Wallet {wallet_id} has less than {valid_amount} available."
        )

    new_hold = Hold(
        wallet_id=wallet_id,
        payment_reference=payment_reference,
        amount=valid_amount,
        status=HoldStatus.HELD,
    )
    try:
        # The savepoint keeps the session usable if a concurrent request on
        # another wallet inserted the same payment reference first.
        with session.begin_nested():
            session.add(new_hold)
            session.flush()
            _add_entry(session, wallet_id, EntryType.HOLD, valid_amount, new_hold)
            session.flush()
    except IntegrityError as error:
        if _violated_constraint(error) != HOLD_REFERENCE_UNIQUE_CONSTRAINT:
            raise
        winner = _find_hold(session, payment_reference)
        if winner is None:
            raise
        return _replay_or_conflict(winner, wallet_id, valid_amount)
    return new_hold


def charge(
    session: Session,
    payment_reference: str,
    fee: Decimal,
    agent_wallet_id: int | None = None,
) -> Hold:
    """Turn a HELD hold into CHARGED and book the fee. Only flushes."""
    # Locks the hold row: a parallel charge or release waits here, then sees
    # the status we committed.
    target = _require_hold(session, payment_reference)
    valid_fee = _validate_fee(fee)
    if valid_fee > target.amount:
        raise InvalidAmount(
            f"Fee {valid_fee} is larger than the hold amount {target.amount}."
        )
    if agent_wallet_id is not None:
        _require_agent_wallet(session, agent_wallet_id)

    if target.status == HoldStatus.CHARGED:
        return target
    if target.status == HoldStatus.RELEASED:
        raise InvalidHoldState(
            f"Hold {payment_reference!r} is RELEASED and cannot be charged."
        )

    system_wallet = get_system_wallet(session)

    commission = Decimal(0)
    if agent_wallet_id is not None:
        commission = calculate_commission(valid_fee)
    fee_income = valid_fee - commission

    # All checks passed: from here on we only write.
    _add_entry(session, target.wallet_id, EntryType.CHARGE, target.amount, target)
    if agent_wallet_id is not None:
        _add_entry(session, agent_wallet_id, EntryType.COMMISSION, commission, target)
    _add_entry(session, system_wallet.id, EntryType.FEE_INCOME, fee_income, target)
    target.status = HoldStatus.CHARGED
    session.flush()
    return target


def release(session: Session, payment_reference: str) -> Hold:
    """Turn a HELD hold into RELEASED and give the money back. Only flushes."""
    target = _require_hold(session, payment_reference)  # locks the hold row

    if target.status == HoldStatus.RELEASED:
        return target
    if target.status == HoldStatus.CHARGED:
        raise InvalidHoldState(
            f"Hold {payment_reference!r} is CHARGED and cannot be released."
        )

    _add_entry(
        session, target.wallet_id, EntryType.HOLD_RELEASE, target.amount, target
    )
    target.status = HoldStatus.RELEASED
    session.flush()
    return target