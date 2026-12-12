from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

from app.fraud.chain import FraudContext, FraudHandler


class PaymentStateName(str, Enum):
    PENDING = "PENDING"
    AUTHORIZED = "AUTHORIZED"
    CAPTURED = "CAPTURED"
    FAILED = "FAILED"


class WalletInterface(Protocol):
    def get_balance(self, wallet_id: str) -> float: ...
    def hold(self, wallet_id: str, amount: float, idempotency_key: str) -> str: ...
    def release(self, wallet_id: str, hold_id: str, idempotency_key: str) -> None: ...
    def charge(self, wallet_id: str, hold_id: str, amount: float, idempotency_key: str) -> None: ...


@dataclass
class PaymentRecord:
    payment_id: str
    wallet_id: str
    amount: float
    idempotency_key: str
    state: PaymentStateName = PaymentStateName.PENDING
    hold_id: str | None = None
    failure_reason: str | None = None
    metadata: dict = field(default_factory=dict)


class PaymentState(ABC):
    @abstractmethod
    def step(
        self,
        record: PaymentRecord,
        wallet: WalletInterface,
        fraud_chain: FraudHandler,
    ) -> "PaymentState":
        ...


class PendingPaymentState(PaymentState):
    def step(
        self,
        record: PaymentRecord,
        wallet: WalletInterface,
        fraud_chain: FraudHandler,
    ) -> PaymentState:
        record.state = PaymentStateName.PENDING
        fraud_reason = fraud_chain.check(
            FraudContext(
                payment_id=record.payment_id,
                wallet_id=record.wallet_id,
                amount=record.amount,
                metadata=record.metadata,
            )
        )
        if fraud_reason:
            record.failure_reason = fraud_reason
            record.state = PaymentStateName.FAILED
            return FailedPaymentState()

        if wallet.get_balance(record.wallet_id) < record.amount:
            record.failure_reason = "INSUFFICIENT_BALANCE"
            record.state = PaymentStateName.FAILED
            return FailedPaymentState()

        record.hold_id = wallet.hold(record.wallet_id, record.amount, record.idempotency_key)
        record.state = PaymentStateName.AUTHORIZED
        return AuthorizedPaymentState()


class AuthorizedPaymentState(PaymentState):
    def step(
        self,
        record: PaymentRecord,
        wallet: WalletInterface,
        fraud_chain: FraudHandler,
    ) -> PaymentState:
        if not record.hold_id:
            record.failure_reason = "MISSING_HOLD_ID"
            record.state = PaymentStateName.FAILED
            return FailedPaymentState()

        wallet.charge(
            record.wallet_id,
            record.hold_id,
            record.amount,
            f"{record.idempotency_key}:charge",
        )
        record.state = PaymentStateName.CAPTURED
        return CapturedPaymentState()


class CapturedPaymentState(PaymentState):
    def step(
        self,
        record: PaymentRecord,
        wallet: WalletInterface,
        fraud_chain: FraudHandler,
    ) -> PaymentState:
        record.state = PaymentStateName.CAPTURED
        return self


class FailedPaymentState(PaymentState):
    def step(
        self,
        record: PaymentRecord,
        wallet: WalletInterface,
        fraud_chain: FraudHandler,
    ) -> PaymentState:
        record.state = PaymentStateName.FAILED
        return self


class PaymentService:
    def __init__(self, wallet: WalletInterface, fraud_chain: FraudHandler) -> None:
        self._wallet = wallet
        self._fraud_chain = fraud_chain
        self._by_idempotency_key: dict[str, PaymentRecord] = {}

    def submit_payment(
        self,
        payment_id: str,
        wallet_id: str,
        amount: float,
        idempotency_key: str,
        metadata: dict | None = None,
    ) -> PaymentRecord:
        existing = self._by_idempotency_key.get(idempotency_key)
        if existing is not None:
            return existing

        record = PaymentRecord(
            payment_id=payment_id,
            wallet_id=wallet_id,
            amount=amount,
            idempotency_key=idempotency_key,
            metadata=metadata or {},
        )
        state: PaymentState = PendingPaymentState()
        while isinstance(state, (PendingPaymentState, AuthorizedPaymentState)):
            state = state.step(record, self._wallet, self._fraud_chain)

        self._by_idempotency_key[idempotency_key] = record
        return record
