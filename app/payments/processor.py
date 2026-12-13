from __future__ import annotations

import importlib
import threading
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from types import SimpleNamespace
from typing import Any, Protocol


class PaymentState(StrEnum):
    INITIATED = "INITIATED"
    FUNDS_HELD = "FUNDS_HELD"
    SENT_TO_BILLER = "SENT_TO_BILLER"
    COMPLETED = "COMPLETED"
    CAPTURED = "CAPTURED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
    REJECTED = "REJECTED"
    REFUNDED = "REFUNDED"


PaymentStateName = PaymentState


class BillerOutcome(StrEnum):
    CONFIRMED = "CONFIRMED"
    REFUSED = "REFUSED"
    ACCEPTED_PENDING = "ACCEPTED_PENDING"
    TIMEOUT = "TIMEOUT"


class BillerQueryStatus(StrEnum):
    CONFIRMED = "CONFIRMED"
    REFUSED = "REFUSED"
    NOT_FOUND = "NOT_FOUND"


_ALLOWED_TRANSITIONS: dict[PaymentState, frozenset[PaymentState]] = {
    PaymentState.INITIATED: frozenset(
        {PaymentState.FUNDS_HELD, PaymentState.REJECTED, PaymentState.FAILED}
    ),
    PaymentState.FUNDS_HELD: frozenset(
        {PaymentState.SENT_TO_BILLER, PaymentState.FAILED}
    ),
    PaymentState.SENT_TO_BILLER: frozenset(
        {
            PaymentState.COMPLETED,
            PaymentState.CAPTURED,
            PaymentState.FAILED,
            PaymentState.UNKNOWN,
        }
    ),
    PaymentState.UNKNOWN: frozenset(
        {
            PaymentState.COMPLETED,
            PaymentState.CAPTURED,
            PaymentState.FAILED,
            PaymentState.SENT_TO_BILLER,
        }
    ),
    PaymentState.FAILED: frozenset({PaymentState.REFUNDED}),
    PaymentState.COMPLETED: frozenset(),
    PaymentState.CAPTURED: frozenset(),
    PaymentState.REJECTED: frozenset(),
    PaymentState.REFUNDED: frozenset(),
}

_TERMINAL_STATES = frozenset(
    {
        PaymentState.COMPLETED,
        PaymentState.CAPTURED,
        PaymentState.REJECTED,
        PaymentState.REFUNDED,
        PaymentState.FAILED,
    }
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _to_decimal(value: Decimal | float | str) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _coerce_outcome(raw: object) -> BillerOutcome:
    if isinstance(raw, BillerOutcome):
        return raw
    return BillerOutcome(str(raw).strip().upper())


def _build_fraud_context(wallet_id: str, amount: Decimal) -> Any:
    fallback = SimpleNamespace(
        wallet_id=wallet_id,
        amount=amount,
        service_code=None,
        metadata={},
    )
    try:
        chain_mod = importlib.import_module("app.fraud.chain")
        ctx_cls = getattr(chain_mod, "FraudContext", None)
        if callable(ctx_cls):
            for kwargs in (
                {
                    "wallet_id": wallet_id,
                    "amount": amount,
                    "service_code": None,
                    "metadata": {},
                },
                {"wallet_id": wallet_id, "amount": amount, "metadata": {}},
                {"wallet_id": wallet_id, "amount": amount},
            ):
                try:
                    return ctx_cls(**kwargs)
                except TypeError:
                    continue
    except (ImportError, AttributeError, TypeError):
        return fallback
    return fallback


@dataclass(frozen=True)
class BillInquiry:
    payment_id: str
    biller_reference: str | None
    service_code: str | None
    amount: Decimal
    payment_reference: str | None = None


@dataclass(frozen=True)
class PayResult:
    outcome: BillerOutcome
    biller_transaction_id: str | None = None
    message: str | None = None


@dataclass
class PaymentRecord:
    payment_id: str
    wallet_id: str
    amount: Decimal
    idempotency_key: str
    payment_reference: str | None = None
    biller_reference: str | None = None
    service_code: str | None = None
    hold_id: str | None = None
    state: PaymentState = PaymentState.INITIATED
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
    history: list[tuple[PaymentState, datetime]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.history:
            self.history.append((self.state, self.created_at))

    def transition(self, new_state: PaymentState) -> None:
        if new_state == self.state:
            return
        if new_state not in _ALLOWED_TRANSITIONS[self.state]:
            raise ValueError(f"invalid transition {self.state} -> {new_state}")
        now = _utc_now()
        self.state = new_state
        self.updated_at = now
        self.history.append((new_state, now))


class BillerAdapter(Protocol):
    def pay(self, record: PaymentRecord) -> PayResult: ...

    def inquire(self, inquiry: BillInquiry) -> BillerQueryStatus: ...


class WalletRepository(Protocol):
    def balance(self, wallet_id: str) -> Decimal: ...

    def hold(
        self,
        wallet_id: str,
        amount: Decimal,
        payment_id: str,
        idempotency_key: str | None = None,
    ) -> bool | str: ...

    def release(
        self,
        wallet_id: str,
        amount: Decimal,
        payment_id: str,
        idempotency_key: str | None = None,
        hold_id: str | None = None,
    ) -> None: ...

    def charge(
        self,
        wallet_id: str,
        amount: Decimal,
        payment_id: str,
        idempotency_key: str | None = None,
        hold_id: str | None = None,
    ) -> None: ...


class IdempotencyRepository(Protocol):
    def claim(self, key: str, payment_id: str) -> str | None: ...

    def get(self, key: str) -> str | None: ...


class PaymentRepository(Protocol):
    def save(self, record: PaymentRecord) -> None: ...

    def get(self, payment_id: str) -> PaymentRecord | None: ...


class FraudChecker(Protocol):
    def check(self, wallet_id: str, amount: Decimal) -> bool: ...


class _InMemoryWallets:
    def __init__(self, balances: Mapping[str, Decimal] | None = None) -> None:
        self._balances: dict[str, Decimal] = dict(balances or {})
        self._holds: dict[str, tuple[str, Decimal]] = {}
        self._lock = threading.Lock()

    def balance(self, wallet_id: str) -> Decimal:
        with self._lock:
            return self._balances.get(wallet_id, Decimal(0))

    def hold(
        self,
        wallet_id: str,
        amount: Decimal,
        payment_id: str,
        idempotency_key: str | None = None,
    ) -> bool:
        with self._lock:
            available = self._balances.get(wallet_id, Decimal(0))
            if available < amount:
                return False
            self._balances[wallet_id] = available - amount
            self._holds[payment_id] = (wallet_id, amount)
            return True

    def release(
        self,
        wallet_id: str,
        amount: Decimal,
        payment_id: str,
        idempotency_key: str | None = None,
        hold_id: str | None = None,
    ) -> None:
        with self._lock:
            held = self._holds.pop(payment_id, None)
            if held is None:
                return
            self._balances[wallet_id] = self._balances.get(wallet_id, Decimal(0)) + held[1]

    def charge(
        self,
        wallet_id: str,
        amount: Decimal,
        payment_id: str,
        idempotency_key: str | None = None,
        hold_id: str | None = None,
    ) -> None:
        with self._lock:
            self._holds.pop(payment_id, None)


class _InMemoryIdempotency:
    def __init__(self) -> None:
        self._keys: dict[str, str] =
