import enum
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class VerificationLevel(enum.StrEnum):
    BASIC = "BASIC"
    VERIFIED = "VERIFIED"


class EntryType(enum.StrEnum):
    TOP_UP = "TOP_UP"
    HOLD = "HOLD"
    HOLD_RELEASE = "HOLD_RELEASE"
    CHARGE = "CHARGE"
    FEE_INCOME = "FEE_INCOME"
    COMMISSION = "COMMISSION"
    REFUND = "REFUND"


class HoldStatus(enum.StrEnum):
    HELD = "HELD"
    RELEASED = "RELEASED"
    CHARGED = "CHARGED"


# Reusable column types
Money = Annotated[Decimal, mapped_column(Numeric(12, 2))]
CreatedAt = Annotated[
    datetime,
    mapped_column(DateTime(timezone=True), server_default=func.now()),
]


def _str_enum(enum_class: type[enum.Enum], name: str) -> Enum:
    """Enum stored as text with a CHECK constraint (easy to change in Alembic)."""
    return Enum(enum_class, name=name, native_enum=False, create_constraint=True)


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    mobile_number: Mapped[str] = mapped_column(String(20), unique=True)
    verification_level: Mapped[VerificationLevel] = mapped_column(
        _str_enum(VerificationLevel, "verification_level"),
        server_default=VerificationLevel.BASIC.value,
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    blocked: Mapped[bool] = mapped_column(server_default=false())
    blocked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[CreatedAt]


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[CreatedAt]


class Wallet(Base):
    """A wallet owned by one customer, one agent, or nobody (system wallet)."""

    __tablename__ = "wallets"
    __table_args__ = (
        CheckConstraint(
            "customer_id IS NULL OR agent_id IS NULL",
            name="at_most_one_owner",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int | None] = mapped_column(
        ForeignKey("customers.id"), unique=True
    )
    agent_id: Mapped[int | None] = mapped_column(
        ForeignKey("agents.id"), unique=True
    )
    created_at: Mapped[CreatedAt]


class Hold(Base):
    """Money reserved for one payment until it is charged or released."""

    __tablename__ = "holds"
    __table_args__ = (CheckConstraint("amount > 0", name="amount_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"), index=True)
    # One hold per payment: a retry with the same reference cannot hold twice.
    payment_reference: Mapped[str] = mapped_column(String(100), unique=True)
    amount: Mapped[Money]
    status: Mapped[HoldStatus] = mapped_column(
        _str_enum(HoldStatus, "hold_status"),
        server_default=HoldStatus.HELD.value,
    )
    created_at: Mapped[CreatedAt]


class LedgerEntry(Base):
    """Append-only money movement. Balances are calculated from these rows."""

    __tablename__ = "ledger_entries"
    __table_args__ = (CheckConstraint("amount > 0", name="amount_positive"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"), index=True)
    hold_id: Mapped[int | None] = mapped_column(ForeignKey("holds.id"))
    reverses_entry_id: Mapped[int | None] = mapped_column(
        ForeignKey("ledger_entries.id")
    )
    entry_type: Mapped[EntryType] = mapped_column(_str_enum(EntryType, "entry_type"))
    amount: Mapped[Money]
    # External reference, e.g. the agent's receipt number for a top-up.
    reference: Mapped[str | None] = mapped_column(String(255))
    # Links the entry to a payment in the Payments module (no FK yet).
    payment_reference: Mapped[str | None] = mapped_column(String(100), index=True)
    created_at: Mapped[CreatedAt]