from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts.models import (
    Customer,
    EntryType,
    LedgerEntry,
    VerificationLevel,
    Wallet,
)
from app.accounts.service import (
    ENTRY_EFFECTS,
    Balance,
    InvalidAmount,
    MobileNumberAlreadyRegistered,
    WalletNotFound,
    get_balance,
    get_history,
    register_customer,
    top_up,
)

MOBILE = "01012345678"
MISSING_WALLET_ID = 2_147_483_647  # highest possible id, never reached in a test run


def _register(session: Session, mobile_number: str = MOBILE) -> int:
    """Register a customer and return the id of their wallet."""
    customer = register_customer(session, "Test Customer", mobile_number)
    return session.scalars(
        select(Wallet.id).where(Wallet.customer_id == customer.id)
    ).one()


def _ledger_entries(session: Session, wallet_id: int) -> list[LedgerEntry]:
    return list(
        session.scalars(select(LedgerEntry).where(LedgerEntry.wallet_id == wallet_id))
    )


# ---------------------------------------------------------------------------
# register_customer
# ---------------------------------------------------------------------------

def test_registering_creates_a_basic_customer_with_an_empty_wallet(
    db_session: Session,
):
    customer = register_customer(db_session, "Test Customer", MOBILE)

    wallets = db_session.scalars(
        select(Wallet).where(Wallet.customer_id == customer.id)
    ).all()

    assert customer.name == "Test Customer"
    assert customer.mobile_number == MOBILE
    assert customer.verification_level == VerificationLevel.BASIC
    assert len(wallets) == 1
    assert get_balance(db_session, wallets[0].id) == Balance(
        available=Decimal("0.00"), held=Decimal("0.00")
    )


def test_registering_the_same_mobile_number_twice_raises_already_registered(
    db_session: Session,
):
    register_customer(db_session, "First Customer", MOBILE)

    with pytest.raises(MobileNumberAlreadyRegistered):
        register_customer(db_session, "Second Customer", MOBILE)

    # The session is still usable and only the first customer exists.
    count = db_session.scalar(
        select(func.count()).select_from(Customer).where(
            Customer.mobile_number == MOBILE
        )
    )
    assert count == 1


# ---------------------------------------------------------------------------
# top_up and get_balance
# ---------------------------------------------------------------------------

def test_top_up_of_100_gives_available_100_and_held_0(db_session: Session):
    wallet_id = _register(db_session)

    top_up(db_session, wallet_id, Decimal("100.00"), "TOPUP-1")

    assert get_balance(db_session, wallet_id) == Balance(
        available=Decimal("100.00"), held=Decimal("0.00")
    )


def test_two_top_ups_add_up_in_the_available_balance(db_session: Session):
    wallet_id = _register(db_session)

    top_up(db_session, wallet_id, Decimal("100.00"), "TOPUP-1")
    top_up(db_session, wallet_id, Decimal("50.25"), "TOPUP-2")

    assert get_balance(db_session, wallet_id) == Balance(
        available=Decimal("150.25"), held=Decimal("0.00")
    )


def test_top_up_creates_exactly_one_top_up_ledger_entry_with_amount_and_reference(
    db_session: Session,
):
    wallet_id = _register(db_session)

    returned_entry = top_up(db_session, wallet_id, Decimal("100.00"), "TOPUP-1")

    entries = _ledger_entries(db_session, wallet_id)
    assert entries == [returned_entry]
    assert entries[0].entry_type == EntryType.TOP_UP
    assert entries[0].amount == Decimal("100.00")
    assert entries[0].reference == "TOPUP-1"
    assert entries[0].wallet_id == wallet_id


@pytest.mark.parametrize(
    "bad_amount",
    [
        pytest.param(Decimal("0.00"), id="zero"),
        pytest.param(Decimal("-10.00"), id="negative"),
    ],
)
def test_top_up_of_zero_or_negative_amount_raises_invalid_amount_and_writes_nothing(
    db_session: Session, bad_amount: Decimal
):
    wallet_id = _register(db_session)

    with pytest.raises(InvalidAmount):
        top_up(db_session, wallet_id, bad_amount, "TOPUP-BAD")

    assert _ledger_entries(db_session, wallet_id) == []


def test_top_up_with_three_decimal_places_raises_invalid_amount(db_session: Session):
    wallet_id = _register(db_session)

    with pytest.raises(InvalidAmount):
        top_up(db_session, wallet_id, Decimal("10.005"), "TOPUP-BAD")

    assert _ledger_entries(db_session, wallet_id) == []


def test_top_up_for_a_wallet_that_does_not_exist_raises_wallet_not_found(
    db_session: Session,
):
    with pytest.raises(WalletNotFound):
        top_up(db_session, MISSING_WALLET_ID, Decimal("100.00"), "TOPUP-1")

    count = db_session.scalar(select(func.count()).select_from(LedgerEntry))
    assert count == 0


@pytest.mark.parametrize(
    "top_up_amount",
    [
        pytest.param(None, id="empty-wallet"),
        pytest.param(Decimal("100.00"), id="after-top-up"),
    ],
)
def test_balance_values_are_decimals_with_exactly_two_decimal_places(
    db_session: Session, top_up_amount: Decimal | None
):
    wallet_id = _register(db_session)
    if top_up_amount is not None:
        top_up(db_session, wallet_id, top_up_amount, "TOPUP-1")

    balance = get_balance(db_session, wallet_id)

    for value in (balance.available, balance.held):
        assert isinstance(value, Decimal)
        assert value.as_tuple().exponent == -2


def test_top_up_with_a_float_amount_raises_invalid_amount(db_session: Session):
    """The brief says money never uses floating point, so a float is refused."""
    wallet_id = _register(db_session)

    with pytest.raises(InvalidAmount):
        top_up(db_session, wallet_id, 10.5, "TOPUP-FLOAT")

    assert _ledger_entries(db_session, wallet_id) == []


def test_balance_of_a_wallet_that_does_not_exist_raises_wallet_not_found(
    db_session: Session,
):
    with pytest.raises(WalletNotFound):
        get_balance(db_session, MISSING_WALLET_ID)


def test_every_entry_type_has_a_balance_effect():
    """A new EntryType without an ENTRY_EFFECTS line must fail here, not in production."""
    assert set(ENTRY_EFFECTS) == set(EntryType)


# ---------------------------------------------------------------------------
# get_history
# ---------------------------------------------------------------------------

def test_get_history_returns_the_entries_newest_first(db_session: Session):
    wallet_id = _register(db_session)
    # The newer entry is inserted first (lower id), so ordering by id would be wrong.
    for reference, created_at in (
        ("NEWER", datetime(2026, 12, 2, 10, 0, tzinfo=UTC)),
        ("OLDER", datetime(2026, 12, 1, 10, 0, tzinfo=UTC)),
    ):
        db_session.add(
            LedgerEntry(
                wallet_id=wallet_id,
                entry_type=EntryType.TOP_UP,
                amount=Decimal("10.00"),
                reference=reference,
                created_at=created_at,
            )
        )
    db_session.flush()

    history = get_history(db_session, wallet_id)

    assert isinstance(history, list)
    assert [entry.reference for entry in history] == ["NEWER", "OLDER"]


def test_get_history_for_an_unknown_wallet_raises_wallet_not_found(
    db_session: Session,
):
    with pytest.raises(WalletNotFound):
        get_history(db_session, MISSING_WALLET_ID)