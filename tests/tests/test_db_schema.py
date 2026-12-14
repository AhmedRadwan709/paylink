from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts.models import (
    Agent,
    Customer,
    EntryType,
    Hold,
    LedgerEntry,
    VerificationLevel,
    Wallet,
)

MOBILE = "01012345678"
CHECK_VIOLATION = "23514"
UNIQUE_VIOLATION = "23505"


def _add_customer(session: Session, mobile_number: str = MOBILE) -> Customer:
    customer = Customer(name="Test Customer", mobile_number=mobile_number)
    session.add(customer)
    session.flush()
    return customer


def _add_wallet_for_new_customer(session: Session) -> Wallet:
    customer = _add_customer(session)
    wallet = Wallet(customer_id=customer.id)
    session.add(wallet)
    session.flush()
    return wallet


def _add_hold(
    session: Session, wallet_id: int, payment_reference: str, amount: Decimal
) -> Hold:
    hold = Hold(
        wallet_id=wallet_id, payment_reference=payment_reference, amount=amount
    )
    session.add(hold)
    session.flush()
    return hold


def _violation(
    exc_info: pytest.ExceptionInfo[IntegrityError],
) -> tuple[str | None, str | None]:
    """Return (PostgreSQL error code, constraint name) of the failed statement."""
    original = exc_info.value.orig
    return original.pgcode, original.diag.constraint_name


def test_customer_with_wallet_can_be_saved_and_read_back(db_session: Session):
    customer = _add_customer(db_session)
    db_session.add(Wallet(customer_id=customer.id))
    db_session.flush()
    db_session.expire_all()  # force the next queries to read from the database

    saved = db_session.scalars(
        select(Customer).where(Customer.mobile_number == MOBILE)
    ).one()
    wallet = db_session.scalars(
        select(Wallet).where(Wallet.customer_id == saved.id)
    ).one()

    assert saved.name == "Test Customer"
    assert saved.verification_level == VerificationLevel.BASIC
    assert saved.blocked is False
    assert saved.created_at.tzinfo is not None
    assert wallet.agent_id is None


def test_hold_with_positive_amount_is_saved_with_decimal_amount(db_session: Session):
    wallet = _add_wallet_for_new_customer(db_session)
    _add_hold(db_session, wallet.id, "PAY-OK", Decimal("100.00"))
    db_session.expire_all()

    saved = db_session.scalars(
        select(Hold).where(Hold.payment_reference == "PAY-OK")
    ).one()

    assert saved.amount == Decimal("100.00")
    assert isinstance(saved.amount, Decimal)
    assert saved.status.value == "HELD"


def test_duplicate_mobile_number_is_rejected(db_session: Session):
    _add_customer(db_session, "01011111111")

    with pytest.raises(IntegrityError) as exc_info:
        _add_customer(db_session, "01011111111")

    assert _violation(exc_info) == (UNIQUE_VIOLATION, "uq_customers_mobile_number")


def test_duplicate_hold_payment_reference_is_rejected(db_session: Session):
    wallet = _add_wallet_for_new_customer(db_session)
    _add_hold(db_session, wallet.id, "PAY-1", Decimal("100.00"))

    with pytest.raises(IntegrityError) as exc_info:
        _add_hold(db_session, wallet.id, "PAY-1", Decimal("50.00"))

    assert _violation(exc_info) == (UNIQUE_VIOLATION, "uq_holds_payment_reference")


def test_hold_with_zero_amount_is_rejected(db_session: Session):
    wallet = _add_wallet_for_new_customer(db_session)

    with pytest.raises(IntegrityError) as exc_info:
        _add_hold(db_session, wallet.id, "PAY-ZERO", Decimal("0.00"))

    assert _violation(exc_info) == (CHECK_VIOLATION, "ck_holds_amount_positive")


def test_wallet_with_both_customer_and_agent_is_rejected(db_session: Session):
    customer = _add_customer(db_session)
    agent = Agent(name="Test Agent")
    db_session.add(agent)
    db_session.flush()

    with pytest.raises(IntegrityError) as exc_info:
        db_session.add(Wallet(customer_id=customer.id, agent_id=agent.id))
        db_session.flush()

    assert _violation(exc_info) == (CHECK_VIOLATION, "ck_wallets_at_most_one_owner")


def test_session_is_still_usable_after_an_integrity_error(db_session: Session):
    _add_customer(db_session, "01022222222")
    db_session.commit()  # releases the savepoint; data stays in the outer transaction

    with pytest.raises(IntegrityError):
        _add_customer(db_session, "01022222222")
    db_session.rollback()  # undoes only the failed work

    count = db_session.scalar(select(func.count()).select_from(Customer))
    assert count == 1

def test_ledger_entry_with_zero_amount_is_rejected(db_session: Session):
    wallet = _add_wallet_for_new_customer(db_session)

    with pytest.raises(IntegrityError) as exc_info:
        db_session.add(
            LedgerEntry(
                wallet_id=wallet.id,
                entry_type=EntryType.TOP_UP,
                amount=Decimal("0.00"),
                reference="TOPUP-ZERO",
            )
        )
        db_session.flush()

    assert _violation(exc_info) == (
        CHECK_VIOLATION,
        "ck_ledger_entries_amount_positive",
    )

# Keep these last: they only prove something if earlier tests wrote data.
@pytest.mark.parametrize("model", [Customer, Agent, Hold, LedgerEntry])
def test_tables_without_seed_data_are_empty_at_the_start_of_every_test(
    db_session: Session, model
):
    count = db_session.scalar(select(func.count()).select_from(model))
    assert count == 0


def test_no_customer_or_agent_wallets_exist_at_the_start_of_every_test(
    db_session: Session,
):
    count = db_session.scalar(
        select(func.count())
        .select_from(Wallet)
        .where(Wallet.customer_id.is_not(None) | Wallet.agent_id.is_not(None))
    )
    assert count == 0


def test_exactly_one_system_wallet_exists(db_session: Session):
    count = db_session.scalar(
        select(func.count())
        .select_from(Wallet)
        .where(Wallet.customer_id.is_(None), Wallet.agent_id.is_(None))
    )
    assert count == 1