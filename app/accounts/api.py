"""HTTP routes for accounts and wallets (public interface of the module)."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts.models import EntryType, LedgerEntry, VerificationLevel, Wallet
from app.accounts.service import (
    Balance,
    InvalidAmount,
    MobileNumberAlreadyRegistered,
    WalletNotFound,
    get_balance,
    get_history,
    register_customer,
    top_up,
)
from app.db.session import get_db
from app.money import to_cents

router = APIRouter(tags=["Accounts and Wallet"])

# Domain error -> HTTP status code
ERROR_STATUS_CODES: dict[type[Exception], int] = {
    InvalidAmount: 422,
    WalletNotFound: 404,
    MobileNumberAlreadyRegistered: 409,
}

# Largest id a PostgreSQL integer column can hold; anything above cannot exist.
INT4_MAX = 2_147_483_647

# A money string: digits, optionally a dot and 1 or 2 decimals ("100", "100.5", "100.00").
# No sign, no exponent, no spaces, no underscores.
MONEY_PATTERN = r"^\d{1,10}(\.\d{1,2})?$"

DbSession = Annotated[Session, Depends(get_db)]
WalletId = Annotated[
    int, Path(ge=1, le=INT4_MAX, description="The id of the wallet.")
]


# ---------------------------------------------------------------------------
# Request and response models
# ---------------------------------------------------------------------------

class NewCustomer(BaseModel):
    name: str = Field(min_length=1, max_length=255, examples=["Sara Ahmed"])
    mobile_number: str = Field(
        min_length=1,
        max_length=20,
        description="Must be unique.",
        examples=["01012345678"],
    )


class NewTopUp(BaseModel):
    amount: str = Field(
        pattern=MONEY_PATTERN,
        description="Money as a JSON string with at most 2 decimals, for example "
        "\"100.00\". JSON numbers are rejected.",
        examples=["100.00"],
    )
    reference: str = Field(
        min_length=1,
        max_length=255,
        description="Your reference for this top-up.",
        examples=["TOPUP-1"],
    )


class CustomerCreated(BaseModel):
    customer_id: int
    wallet_id: int
    name: str
    mobile_number: str
    verification_level: VerificationLevel


class BalanceOut(BaseModel):
    available: str = Field(description="Money that can be used.", examples=["647.50"])
    held: str = Field(description="Money reserved for payments.", examples=["352.50"])


class EntryOut(BaseModel):
    entry_type: EntryType
    amount: str = Field(examples=["100.00"])
    reference: str | None
    payment_reference: str | None
    created_at: datetime


class TopUpResult(BaseModel):
    entry: EntryOut
    balance: BalanceOut


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _money(value: Decimal) -> str:
    """A money amount as a string with exactly 2 decimals."""
    return format(to_cents(value), "f")


def _balance_out(balance: Balance) -> BalanceOut:
    return BalanceOut(available=_money(balance.available), held=_money(balance.held))


def _entry_out(entry: LedgerEntry) -> EntryOut:
    return EntryOut(
        entry_type=entry.entry_type,
        amount=_money(entry.amount),
        reference=entry.reference,
        payment_reference=entry.payment_reference,
        created_at=entry.created_at,
    )


def _detail(error: Exception) -> str:
    if isinstance(error, MobileNumberAlreadyRegistered):
        return "This mobile number is already registered."
    return str(error)


@contextmanager
def _translated_errors() -> Iterator[None]:
    """Turn the known domain errors into HTTP errors with a short message."""
    try:
        yield
    except tuple(ERROR_STATUS_CODES) as error:
        raise HTTPException(
            status_code=ERROR_STATUS_CODES[type(error)], detail=_detail(error)
        ) from error


@contextmanager
def _write_transaction(session: Session) -> Iterator[None]:
    """Commit once if the block succeeds; roll back on any error."""
    with _translated_errors():
        try:
            yield
            session.commit()
        except Exception:
            session.rollback()
            raise


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post(
    "/customers",
    status_code=201,
    summary="Register a customer",
    description="Creates a BASIC customer and their wallet.",
    responses={409: {"description": "The mobile number is already registered."}},
)
def create_customer(body: NewCustomer, session: DbSession) -> CustomerCreated:
    with _write_transaction(session):
        customer = register_customer(session, body.name, body.mobile_number)
        wallet_id = session.scalars(
            select(Wallet.id).where(Wallet.customer_id == customer.id)
        ).one()
        created = CustomerCreated(
            customer_id=customer.id,
            wallet_id=wallet_id,
            name=customer.name,
            mobile_number=customer.mobile_number,
            verification_level=customer.verification_level,
        )
    return created


@router.post(
    "/wallets/{wallet_id}/top-ups",
    status_code=201,
    summary="Top up a wallet",
    description="Adds money to the wallet. Returns the new ledger entry and the "
    "new balance. Amounts are JSON strings with at most 2 decimals.",
    responses={
        404: {"description": "The wallet does not exist."},
        422: {"description": "The amount or another field is invalid."},
    },
)
def create_top_up(
    wallet_id: WalletId, body: NewTopUp, session: DbSession
) -> TopUpResult:
    with _write_transaction(session):
        entry = top_up(session, wallet_id, Decimal(body.amount), body.reference)
        balance = get_balance(session, wallet_id)
        result = TopUpResult(entry=_entry_out(entry), balance=_balance_out(balance))
    return result


@router.get(
    "/wallets/{wallet_id}/balance",
    summary="Get a wallet balance",
    description="Available and held money, calculated from the ledger.",
    responses={404: {"description": "The wallet does not exist."}},
)
def read_balance(wallet_id: WalletId, session: DbSession) -> BalanceOut:
    with _translated_errors():
        return _balance_out(get_balance(session, wallet_id))


@router.get(
    "/wallets/{wallet_id}/transactions",
    summary="List a wallet's transactions",
    description="Ledger entries of the wallet, newest first.",
    responses={404: {"description": "The wallet does not exist."}},
)
def read_transactions(wallet_id: WalletId, session: DbSession) -> list[EntryOut]:
    with _translated_errors():
        return [_entry_out(entry) for entry in get_history(session, wallet_id)]