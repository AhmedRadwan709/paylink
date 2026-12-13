import functools
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.accounts import service as wallet_service
from app.accounts.models import EntryType, Hold, HoldStatus, LedgerEntry, Wallet
from app.accounts.service import (
    InsufficientFunds,
    charge,
    get_balance,
    hold,
    register_customer,
    top_up,
)

TOP_UP_AMOUNT = Decimal("1000.00")
RACE_HOLD_AMOUNT = Decimal("800.00")  # two of these do not fit in 1000.00
CHARGE_HOLD_AMOUNT = Decimal("352.50")  # bill 350.00 + fee 2.50
FEE = Decimal("2.50")

RACE_ATTEMPTS = 5
RACE_WINDOW_SECONDS = 0.5  # pause that makes the race happen every time without locks
LOCK_TIMEOUT_SECONDS = 10  # the database gives up waiting for a lock after this
THREAD_TIMEOUT_SECONDS = 30  # last resort: the test fails instead of hanging


@dataclass
class Outcome:
    value: object = None
    error: Exception | None = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _slowed_down(function: Callable, delay_seconds: float) -> Callable:
    """Wrap a service function so it pauses after running (widens the race window)."""

    @functools.wraps(function)
    def wrapper(*args, **kwargs):
        result = function(*args, **kwargs)
        time.sleep(delay_seconds)
        return result

    return wrapper


def _run_in_parallel(
    factory: sessionmaker[Session],
    operations: list[Callable[[Session], object]],
) -> list[Outcome]:
    """Run each operation in its own thread with its own Session, all at once.

    Every thread opens a transaction, waits at a barrier, runs its operation and
    commits. Errors are collected, not raised, so the test can inspect them.
    """
    barrier = threading.Barrier(len(operations), timeout=THREAD_TIMEOUT_SECONDS)
    outcomes = [Outcome() for _ in operations]

    def work(outcome: Outcome, operation: Callable[[Session], object]) -> None:
        try:
            with factory() as session:
                # SET LOCAL also starts the transaction before the barrier.
                session.execute(
                    text(f"SET LOCAL lock_timeout = '{LOCK_TIMEOUT_SECONDS}s'")
                )
                barrier.wait()
                outcome.value = operation(session)
                session.commit()
        except Exception as error:  # noqa: BLE001 - report any worker error to the test
            outcome.error = error

    threads = [
        threading.Thread(target=work, args=(outcome, operation), daemon=True)
        for outcome, operation in zip(outcomes, operations, strict=True)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=THREAD_TIMEOUT_SECONDS)
        if thread.is_alive():
            pytest.fail("A worker thread did not finish in time: possible deadlock.")
    return outcomes


def _hold_operation(
    wallet_id: int, amount: Decimal, payment_reference: str
) -> Callable[[Session], object]:
    def operation(session: Session) -> object:
        return hold(session, wallet_id, amount, payment_reference).payment_reference

    return operation


def _charge_operation(payment_reference: str) -> Callable[[Session], object]:
    def operation(session: Session) -> object:
        return charge(session, payment_reference, FEE).status

    return operation


def _committed_funded_wallet(
    factory: sessionmaker[Session], mobile_number: str
) -> int:
    """Register a customer and top up 1000.00, really committed. Returns wallet id."""
    with factory() as session:
        customer = register_customer(session, "Sara", mobile_number)
        wallet_id = session.scalars(
            select(Wallet.id).where(Wallet.customer_id == customer.id)
        ).one()
        top_up(session, wallet_id, TOP_UP_AMOUNT, f"TOPUP-{mobile_number}")
        session.commit()
    return wallet_id


def _commit_hold(
    factory: sessionmaker[Session],
    wallet_id: int,
    amount: Decimal,
    payment_reference: str,
) -> None:
    with factory() as session:
        hold(session, wallet_id, amount, payment_reference)
        session.commit()


def _committed_balance(
    factory: sessionmaker[Session], wallet_id: int
) -> tuple[Decimal, Decimal]:
    with factory() as session:
        balance = get_balance(session, wallet_id)
        return balance.available, balance.held


def _count_holds(factory: sessionmaker[Session], wallet_id: int) -> int:
    with factory() as session:
        return session.scalar(
            select(func.count()).select_from(Hold).where(Hold.wallet_id == wallet_id)
        )


def _count_wallet_entries(
    factory: sessionmaker[Session], wallet_id: int, entry_type: EntryType
) -> int:
    with factory() as session:
        return session.scalar(
            select(func.count())
            .select_from(LedgerEntry)
            .where(
                LedgerEntry.wallet_id == wallet_id,
                LedgerEntry.entry_type == entry_type,
            )
        )


def _count_fee_income(factory: sessionmaker[Session], payment_reference: str) -> int:
    with factory() as session:
        return session.scalar(
            select(func.count())
            .select_from(LedgerEntry)
            .where(
                LedgerEntry.entry_type == EntryType.FEE_INCOME,
                LedgerEntry.payment_reference == payment_reference,
            )
        )


def _hold_status(factory: sessionmaker[Session], payment_reference: str) -> HoldStatus:
    with factory() as session:
        return session.scalars(
            select(Hold.status).where(Hold.payment_reference == payment_reference)
        ).one()


# ---------------------------------------------------------------------------
# Hard case #4: two payments at the same moment, the balance covers only one
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("attempt", range(RACE_ATTEMPTS))
def test_two_parallel_holds_on_one_wallet_let_only_one_succeed(
    attempt: int, committed_session_factory: sessionmaker[Session], monkeypatch
):
    factory = committed_session_factory
    # Pause after each balance check so both threads read the balance before
    # either one writes. Without locking this makes the race happen every time.
    monkeypatch.setattr(
        wallet_service,
        "get_balance",
        _slowed_down(wallet_service.get_balance, RACE_WINDOW_SECONDS),
    )
    wallet_id = _committed_funded_wallet(factory, f"010100{attempt:05d}")

    outcomes = _run_in_parallel(
        factory,
        [
            _hold_operation(wallet_id, RACE_HOLD_AMOUNT, f"RACE-{attempt}-A"),
            _hold_operation(wallet_id, RACE_HOLD_AMOUNT, f"RACE-{attempt}-B"),
        ],
    )

    errors = [outcome.error for outcome in outcomes]
    succeeded = [outcome for outcome in outcomes if outcome.error is None]
    failed = [outcome for outcome in outcomes if outcome.error is not None]
    assert len(succeeded) == 1, f"Expected one success, got errors: {errors!r}"
    assert len(failed) == 1, f"Expected one failure, got errors: {errors!r}"
    assert isinstance(failed[0].error, InsufficientFunds), repr(failed[0].error)

    available, held = _committed_balance(factory, wallet_id)
    assert (available, held) == (Decimal("200.00"), Decimal("800.00"))
    assert available >= 0
    assert _count_holds(factory, wallet_id) == 1
    assert _count_wallet_entries(factory, wallet_id, EntryType.HOLD) == 1


# ---------------------------------------------------------------------------
# Two parallel charges of the same hold
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("attempt", range(RACE_ATTEMPTS))
def test_two_parallel_charges_of_the_same_hold_write_only_one_charge_entry(
    attempt: int, committed_session_factory: sessionmaker[Session], monkeypatch
):
    factory = committed_session_factory
    reference = f"RACE-CHARGE-{attempt}"
    wallet_id = _committed_funded_wallet(factory, f"010200{attempt:05d}")
    _commit_hold(factory, wallet_id, CHARGE_HOLD_AMOUNT, reference)
    # Pause between the status check and the writes inside charge.
    monkeypatch.setattr(
        wallet_service,
        "get_system_wallet",
        _slowed_down(wallet_service.get_system_wallet, RACE_WINDOW_SECONDS),
    )

    outcomes = _run_in_parallel(
        factory, [_charge_operation(reference), _charge_operation(reference)]
    )

    errors = [outcome.error for outcome in outcomes if outcome.error is not None]
    assert errors == []
    assert _count_wallet_entries(factory, wallet_id, EntryType.CHARGE) == 1
    assert _count_fee_income(factory, reference) == 1
    assert _committed_balance(factory, wallet_id) == (
        Decimal("647.50"),
        Decimal("0.00"),
    )
    assert _hold_status(factory, reference) == HoldStatus.CHARGED