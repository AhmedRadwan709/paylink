from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts.models import (
    Agent,
    EntryType,
    Hold,
    HoldStatus,
    LedgerEntry,
    Wallet,
)
from app.accounts.service import (
    HoldNotFound,
    InsufficientFunds,
    InvalidAmount,
    InvalidHoldState,
    PaymentReferenceConflict,
    WalletNotFound,
    charge,
    get_balance,
    get_system_wallet,
    hold,
    register_customer,
    release,
    top_up,
)

MOBILE = "01012345678"
TOP_UP_AMOUNT = Decimal("1000.00")
HOLD_AMOUNT = Decimal("352.50")  # bill 350.00 + fee 2.50
FEE = Decimal("2.50")
REFERENCE = "PAY-1"
MISSING_WALLET_ID = 2_147_483_647  # highest possible id, never reached in a test run


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _funded_wallet(
    session: Session,
    amount: Decimal = TOP_UP_AMOUNT,
    mobile_number: str = MOBILE,
) -> int:
    """Register a customer, top up their wallet and return the wallet id."""
    customer = register_customer(session, "Sara", mobile_number)
    wallet_id = session.scalars(
        select(Wallet.id).where(Wallet.customer_id == customer.id)
    ).one()
    top_up(session, wallet_id, amount, f"TOPUP-{mobile_number}")
    return wallet_id


def _held_wallet(session: Session) -> int:
    """Sara's wallet after topping up 1000.00 and holding 352.50 as PAY-1."""
    wallet_id = _funded_wallet(session)
    hold(session, wallet_id, HOLD_AMOUNT, REFERENCE)
    return wallet_id


def _agent_wallet_id(session: Session) -> int:
    agent = Agent(name="Test Agent")
    session.add(agent)
    session.flush()
    wallet = Wallet(agent_id=agent.id)
    session.add(wallet)
    session.flush()
    return wallet.id


def _system_wallet_id(session: Session) -> int:
    return get_system_wallet(session).id


def _balance(session: Session, wallet_id: int) -> tuple[Decimal, Decimal]:
    balance = get_balance(session, wallet_id)
    return balance.available, balance.held


def _count(session: Session, model: type) -> int:
    return session.scalar(select(func.count()).select_from(model))


def _written(session: Session) -> tuple[int, int]:
    """Number of holds and ledger entries: equal before and after = nothing written."""
    return _count(session, Hold), _count(session, LedgerEntry)


def _count_entries_of_type(session: Session, entry_type: EntryType) -> int:
    return session.scalar(
        select(func.count())
        .select_from(LedgerEntry)
        .where(LedgerEntry.entry_type == entry_type)
    )


def _entries(
    session: Session, wallet_id: int, entry_type: EntryType
) -> list[LedgerEntry]:
    return list(
        session.scalars(
            select(LedgerEntry).where(
                LedgerEntry.wallet_id == wallet_id,
                LedgerEntry.entry_type == entry_type,
            )
        )
    )


def _amounts(
    session: Session, wallet_id: int, entry_type: EntryType
) -> list[Decimal]:
    return sorted(entry.amount for entry in _entries(session, wallet_id, entry_type))


def _holds(session: Session, payment_reference: str) -> list[Hold]:
    return list(
        session.scalars(select(Hold).where(Hold.payment_reference == payment_reference))
    )


def _hold_status(session: Session, payment_reference: str) -> HoldStatus:
    """Status as stored in the database."""
    return session.scalars(
        select(Hold.status).where(Hold.payment_reference == payment_reference)
    ).one()


# ---------------------------------------------------------------------------
# hold
# ---------------------------------------------------------------------------

def test_hold_moves_the_total_from_available_to_held(db_session: Session):
    wallet_id = _funded_wallet(db_session)

    hold(db_session, wallet_id, HOLD_AMOUNT, REFERENCE)

    assert _balance(db_session, wallet_id) == (Decimal("647.50"), Decimal("352.50"))


def test_hold_writes_one_held_hold_row_and_one_linked_hold_entry(db_session: Session):
    wallet_id = _funded_wallet(db_session)

    created = hold(db_session, wallet_id, HOLD_AMOUNT, REFERENCE)

    entries = _entries(db_session, wallet_id, EntryType.HOLD)
    assert _holds(db_session, REFERENCE) == [created]
    assert created.status == HoldStatus.HELD
    assert created.wallet_id == wallet_id
    assert created.amount == HOLD_AMOUNT
    assert len(entries) == 1
    assert entries[0].hold_id == created.id
    assert entries[0].payment_reference == REFERENCE
    assert entries[0].amount == HOLD_AMOUNT


def test_hold_above_available_balance_raises_insufficient_funds_and_writes_nothing(
    db_session: Session,
):
    wallet_id = _funded_wallet(db_session)
    written_before = _written(db_session)

    with pytest.raises(InsufficientFunds):
        hold(db_session, wallet_id, Decimal("1000.01"), REFERENCE)

    assert _written(db_session) == written_before
    assert _balance(db_session, wallet_id) == (TOP_UP_AMOUNT, Decimal("0.00"))


def test_hold_of_exactly_the_available_balance_is_allowed(db_session: Session):
    wallet_id = _funded_wallet(db_session)

    hold(db_session, wallet_id, TOP_UP_AMOUNT, REFERENCE)

    assert _balance(db_session, wallet_id) == (Decimal("0.00"), TOP_UP_AMOUNT)


def test_holding_the_same_reference_twice_returns_the_same_hold_and_writes_once(
    db_session: Session,
):
    wallet_id = _funded_wallet(db_session)

    first = hold(db_session, wallet_id, HOLD_AMOUNT, REFERENCE)
    second = hold(db_session, wallet_id, HOLD_AMOUNT, REFERENCE)

    assert second.id == first.id
    assert len(_holds(db_session, REFERENCE)) == 1
    assert len(_entries(db_session, wallet_id, EntryType.HOLD)) == 1
    assert _balance(db_session, wallet_id) == (Decimal("647.50"), Decimal("352.50"))


def test_same_reference_with_a_different_amount_raises_payment_reference_conflict(
    db_session: Session,
):
    wallet_id = _funded_wallet(db_session)
    hold(db_session, wallet_id, HOLD_AMOUNT, REFERENCE)
    written_before = _written(db_session)

    with pytest.raises(PaymentReferenceConflict):
        hold(db_session, wallet_id, Decimal("100.00"), REFERENCE)

    assert _written(db_session) == written_before
    assert _balance(db_session, wallet_id) == (Decimal("647.50"), Decimal("352.50"))


def test_same_reference_on_a_different_wallet_raises_payment_reference_conflict(
    db_session: Session,
):
    first_wallet_id = _funded_wallet(db_session)
    second_wallet_id = _funded_wallet(db_session, mobile_number="01099999999")
    hold(db_session, first_wallet_id, HOLD_AMOUNT, REFERENCE)
    written_before = _written(db_session)

    with pytest.raises(PaymentReferenceConflict):
        hold(db_session, second_wallet_id, HOLD_AMOUNT, REFERENCE)

    assert _written(db_session) == written_before
    assert _balance(db_session, second_wallet_id) == (TOP_UP_AMOUNT, Decimal("0.00"))


@pytest.mark.parametrize(
    "bad_amount",
    [
        pytest.param(Decimal("0.00"), id="zero"),
        pytest.param(Decimal("-10.00"), id="negative"),
        pytest.param(Decimal("10.005"), id="three-decimals"),
        pytest.param(10.5, id="float"),  # deliberately invalid input
    ],
)
def test_hold_with_an_invalid_amount_raises_invalid_amount_and_writes_nothing(
    db_session: Session, bad_amount: Decimal | float
):
    wallet_id = _funded_wallet(db_session)
    written_before = _written(db_session)

    with pytest.raises(InvalidAmount):
        hold(db_session, wallet_id, bad_amount, REFERENCE)

    assert _written(db_session) == written_before


def test_hold_for_a_wallet_that_does_not_exist_raises_wallet_not_found(
    db_session: Session,
):
    written_before = _written(db_session)

    with pytest.raises(WalletNotFound):
        hold(db_session, MISSING_WALLET_ID, HOLD_AMOUNT, REFERENCE)

    assert _written(db_session) == written_before


# ---------------------------------------------------------------------------
# charge
# ---------------------------------------------------------------------------

def test_charge_without_agent_takes_the_held_total_from_the_customer(
    db_session: Session,
):
    wallet_id = _held_wallet(db_session)

    charged = charge(db_session, REFERENCE, FEE)

    assert charged.status == HoldStatus.CHARGED
    assert _hold_status(db_session, REFERENCE) == HoldStatus.CHARGED
    assert _balance(db_session, wallet_id) == (Decimal("647.50"), Decimal("0.00"))
    assert _amounts(db_session, wallet_id, EntryType.CHARGE) == [HOLD_AMOUNT]


def test_charge_without_agent_pays_the_whole_fee_to_the_system_wallet(
    db_session: Session,
):
    _held_wallet(db_session)
    system_id = _system_wallet_id(db_session)
    balance_before = _balance(db_session, system_id)
    fee_entries_before = _amounts(db_session, system_id, EntryType.FEE_INCOME)

    charge(db_session, REFERENCE, FEE)

    balance_after = _balance(db_session, system_id)
    assert _amounts(db_session, system_id, EntryType.FEE_INCOME) == sorted(
        [*fee_entries_before, Decimal("2.50")]
    )
    assert balance_after[0] - balance_before[0] == Decimal("2.50")
    assert balance_after[1] == balance_before[1]


def test_charge_with_agent_pays_the_commission_to_the_agent_wallet(
    db_session: Session,
):
    wallet_id = _held_wallet(db_session)
    agent_wallet_id = _agent_wallet_id(db_session)

    charge(db_session, REFERENCE, FEE, agent_wallet_id=agent_wallet_id)

    assert _amounts(db_session, agent_wallet_id, EntryType.COMMISSION) == [
        Decimal("1.00")
    ]
    assert _balance(db_session, agent_wallet_id) == (Decimal("1.00"), Decimal("0.00"))
    assert _balance(db_session, wallet_id) == (Decimal("647.50"), Decimal("0.00"))


def test_charge_with_agent_pays_the_rest_of_the_fee_to_the_system_wallet(
    db_session: Session,
):
    _held_wallet(db_session)
    agent_wallet_id = _agent_wallet_id(db_session)
    system_id = _system_wallet_id(db_session)
    balance_before = _balance(db_session, system_id)
    fee_entries_before = _amounts(db_session, system_id, EntryType.FEE_INCOME)

    charge(db_session, REFERENCE, FEE, agent_wallet_id=agent_wallet_id)

    balance_after = _balance(db_session, system_id)
    assert _amounts(db_session, system_id, EntryType.FEE_INCOME) == sorted(
        [*fee_entries_before, Decimal("1.50")]
    )
    assert balance_after[0] - balance_before[0] == Decimal("1.50")


@pytest.mark.parametrize("with_agent", [False, True], ids=["no-agent", "with-agent"])
def test_charge_with_zero_fee_writes_no_fee_income_and_no_commission(
    db_session: Session, with_agent: bool
):
    wallet_id = _held_wallet(db_session)
    agent_wallet_id = _agent_wallet_id(db_session) if with_agent else None
    fee_income_before = _count_entries_of_type(db_session, EntryType.FEE_INCOME)
    commission_before = _count_entries_of_type(db_session, EntryType.COMMISSION)

    charged = charge(
        db_session, REFERENCE, Decimal("0.00"), agent_wallet_id=agent_wallet_id
    )

    assert charged.status == HoldStatus.CHARGED
    assert _count_entries_of_type(db_session, EntryType.FEE_INCOME) == fee_income_before
    assert _count_entries_of_type(db_session, EntryType.COMMISSION) == commission_before
    assert _amounts(db_session, wallet_id, EntryType.CHARGE) == [HOLD_AMOUNT]
    assert _balance(db_session, wallet_id) == (Decimal("647.50"), Decimal("0.00"))


def test_charging_twice_returns_the_same_hold_and_writes_nothing_new(
    db_session: Session,
):
    wallet_id = _held_wallet(db_session)
    agent_wallet_id = _agent_wallet_id(db_session)
    system_id = _system_wallet_id(db_session)
    first = charge(db_session, REFERENCE, FEE, agent_wallet_id=agent_wallet_id)
    written_before = _written(db_session)
    balances_before = [
        _balance(db_session, wallet)
        for wallet in (wallet_id, agent_wallet_id, system_id)
    ]

    second = charge(db_session, REFERENCE, FEE, agent_wallet_id=agent_wallet_id)

    assert second.id == first.id
    assert second.status == HoldStatus.CHARGED
    assert _written(db_session) == written_before
    assert balances_before == [
        _balance(db_session, wallet)
        for wallet in (wallet_id, agent_wallet_id, system_id)
    ]


# ---------------------------------------------------------------------------
# release
# ---------------------------------------------------------------------------

def test_release_gives_the_held_amount_back_with_one_hold_release_entry(
    db_session: Session,
):
    wallet_id = _held_wallet(db_session)

    released = release(db_session, REFERENCE)

    assert released.status == HoldStatus.RELEASED
    assert _hold_status(db_session, REFERENCE) == HoldStatus.RELEASED
    assert _balance(db_session, wallet_id) == (TOP_UP_AMOUNT, Decimal("0.00"))
    assert _amounts(db_session, wallet_id, EntryType.HOLD_RELEASE) == [HOLD_AMOUNT]


def test_releasing_twice_returns_the_same_hold_and_writes_nothing_new(
    db_session: Session,
):
    wallet_id = _held_wallet(db_session)
    first = release(db_session, REFERENCE)
    written_before = _written(db_session)

    second = release(db_session, REFERENCE)

    assert second.id == first.id
    assert second.status == HoldStatus.RELEASED
    assert _written(db_session) == written_before
    assert _balance(db_session, wallet_id) == (TOP_UP_AMOUNT, Decimal("0.00"))


# ---------------------------------------------------------------------------
# Wrong state and unknown reference
# ---------------------------------------------------------------------------

def test_charge_after_release_raises_invalid_hold_state_and_writes_nothing(
    db_session: Session,
):
    wallet_id = _held_wallet(db_session)
    release(db_session, REFERENCE)
    written_before = _written(db_session)

    with pytest.raises(InvalidHoldState):
        charge(db_session, REFERENCE, FEE)

    assert _written(db_session) == written_before
    assert _hold_status(db_session, REFERENCE) == HoldStatus.RELEASED
    assert _balance(db_session, wallet_id) == (TOP_UP_AMOUNT, Decimal("0.00"))


def test_release_after_charge_raises_invalid_hold_state_and_writes_nothing(
    db_session: Session,
):
    wallet_id = _held_wallet(db_session)
    charge(db_session, REFERENCE, FEE)
    written_before = _written(db_session)

    with pytest.raises(InvalidHoldState):
        release(db_session, REFERENCE)

    assert _written(db_session) == written_before
    assert _hold_status(db_session, REFERENCE) == HoldStatus.CHARGED
    assert _balance(db_session, wallet_id) == (Decimal("647.50"), Decimal("0.00"))


def test_charge_with_an_unknown_reference_raises_hold_not_found(db_session: Session):
    written_before = _written(db_session)

    with pytest.raises(HoldNotFound):
        charge(db_session, "PAY-UNKNOWN", FEE)

    assert _written(db_session) == written_before


def test_release_with_an_unknown_reference_raises_hold_not_found(db_session: Session):
    written_before = _written(db_session)

    with pytest.raises(HoldNotFound):
        release(db_session, "PAY-UNKNOWN")

    assert _written(db_session) == written_before


# ---------------------------------------------------------------------------
# get_system_wallet
# ---------------------------------------------------------------------------

def test_get_system_wallet_returns_a_wallet_with_no_customer_and_no_agent(
    db_session: Session,
):
    system_wallet = get_system_wallet(db_session)

    assert system_wallet.customer_id is None
    assert system_wallet.agent_id is None


def test_get_system_wallet_returns_the_same_wallet_every_time(db_session: Session):
    assert get_system_wallet(db_session).id == get_system_wallet(db_session).id


# ---------------------------------------------------------------------------
# Added after review
# ---------------------------------------------------------------------------

def test_replaying_a_hold_of_the_whole_balance_returns_the_same_hold(
    db_session: Session,
):
    """Idempotency must be checked before funds: after holding everything,
    available is 0, but a retry with the same reference must still succeed."""
    wallet_id = _funded_wallet(db_session)
    first = hold(db_session, wallet_id, TOP_UP_AMOUNT, REFERENCE)

    second = hold(db_session, wallet_id, TOP_UP_AMOUNT, REFERENCE)

    assert second.id == first.id
    assert len(_holds(db_session, REFERENCE)) == 1
    assert _balance(db_session, wallet_id) == (Decimal("0.00"), TOP_UP_AMOUNT)


def test_charge_with_a_negative_fee_raises_invalid_amount_and_writes_nothing(
    db_session: Session,
):
    _held_wallet(db_session)
    written_before = _written(db_session)

    with pytest.raises(InvalidAmount):
        charge(db_session, REFERENCE, Decimal("-1.00"))

    assert _written(db_session) == written_before
    assert _hold_status(db_session, REFERENCE) == HoldStatus.HELD


def test_charge_with_an_unknown_agent_wallet_raises_wallet_not_found_and_writes_nothing(
    db_session: Session,
):
    wallet_id = _held_wallet(db_session)
    written_before = _written(db_session)

    with pytest.raises(WalletNotFound):
        charge(db_session, REFERENCE, FEE, agent_wallet_id=MISSING_WALLET_ID)

    assert _written(db_session) == written_before
    assert _hold_status(db_session, REFERENCE) == HoldStatus.HELD
    assert _balance(db_session, wallet_id) == (Decimal("647.50"), Decimal("352.50"))
    

# ---------------------------------------------------------------------------
# Slice 3: deferred checks from the slice 2 review
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("owner", ["customer", "system"])
def test_charge_with_a_non_agent_wallet_as_agent_wallet_raises_wallet_not_found(
    db_session: Session, owner: str
):
    _held_wallet(db_session)
    if owner == "customer":
        not_an_agent_wallet_id = _funded_wallet(db_session, mobile_number="01099999999")
    else:
        not_an_agent_wallet_id = _system_wallet_id(db_session)
    written_before = _written(db_session)

    with pytest.raises(WalletNotFound):
        charge(db_session, REFERENCE, FEE, agent_wallet_id=not_an_agent_wallet_id)

    assert _written(db_session) == written_before
    assert _hold_status(db_session, REFERENCE) == HoldStatus.HELD


def test_charge_with_a_fee_larger_than_the_hold_amount_raises_invalid_amount(
    db_session: Session,
):
    _held_wallet(db_session)
    written_before = _written(db_session)

    with pytest.raises(InvalidAmount):
        charge(db_session, REFERENCE, Decimal("352.51"))  # hold is 352.50

    assert _written(db_session) == written_before
    assert _hold_status(db_session, REFERENCE) == HoldStatus.HELD