from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import Enum
from types import SimpleNamespace
from typing import Any, Protocol


class PaymentState(str, Enum):
    INITIATED = "Initiated"
    FUNDS_HELD = "FundsHeld"
    SENT_TO_BILLER = "SentToBiller"
    COMPLETED = "Completed"
    FAILED = "Failed"
    UNKNOWN = "Unknown"
    REJECTED = "Rejected"
    REFUNDED = "Refunded"


PaymentStateName = PaymentState


class BillerOutcome(str, Enum):
    CONFIRMED = "CONFIRMED"
    REFUSED = "REFUSED"
    ACCEPTED_PENDING = "ACCEPTED_PENDING"
    TIMEOUT = "TIMEOUT"


class BillerQueryStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    REFUSED = "REFUSED"
    NOT_FOUND = "NOT_FOUND"


@dataclass(frozen=True)
class BillInquiry:
    amount: Decimal


@dataclass(frozen=True)
class PayResult:
    outcome: BillerOutcome
    code: str | None = None
    reason: str | None = None


class BillerAdapter(Protocol):
    def inquiry(self, service_code: str, inputs: dict[str, object]) -> BillInquiry: ...
    def pay(self, biller_reference: str, amount: Decimal) -> PayResult: ...
    def query_status(self, biller_reference: str) -> BillerQueryStatus: ...
    def handle_callback(self, payload: dict[str, object]) -> tuple[str, BillerOutcome]: ...


class WalletRepository(Protocol):
    def get_balance(self, wallet_id: str) -> Decimal: ...
    def hold(self, wallet_id: str, amount: Decimal, payment_reference: str) -> None: ...
    def release(self, wallet_id: str, amount: Decimal, payment_reference: str) -> None: ...
    def charge(self, wallet_id: str, amount: Decimal, payment_reference: str) -> None: ...


class IdempotencyRepository(Protocol):
    def get_payment_id(self, idempotency_key: str) -> str | None: ...
    def claim_key(self, idempotency_key: str, payment_id: str) -> bool: ...


class PaymentRepository(Protocol):
    def save(self, record: PaymentRecord) -> None: ...
    def get(self, payment_id: str) -> PaymentRecord | None: ...
    def get_by_biller_reference(self, biller_reference: str) -> PaymentRecord | None: ...


class FraudChecker(Protocol):
    def is_allowed(self, wallet_id: str, amount: Decimal, service_code: str) -> bool: ...


@dataclass
class PaymentRecord:
    payment_id: str
    payment_reference: str
    biller_reference: str
    wallet_id: str
    service_code: str
    amount: Decimal
    state: PaymentState = PaymentState.INITIATED
    failure_code: str | None = None
    failure_reason: str | None = None
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def transition(self, new_state: PaymentState) -> None:
        self.state = new_state
        self.updated_at = datetime.now(UTC)


class _InMemoryPaymentRepo:
    def __init__(self) -> None:
        self._by_id: dict[str, PaymentRecord] = {}
        self._by_biller_ref: dict[str, PaymentRecord] = {}

    def save(self, record: PaymentRecord) -> None:
        self._by_id[record.payment_id] = record
        if record.biller_reference:
            self._by_biller_ref[record.biller_reference] = record

    def get(self, payment_id: str) -> PaymentRecord | None:
        return self._by_id.get(payment_id)

    def get_by_biller_reference(self, biller_reference: str) -> PaymentRecord | None:
        return self._by_biller_ref.get(biller_reference)


class _InMemoryIdempotencyRepo:
    def __init__(self) -> None:
        self._keys: dict[str, str] = {}

    def get_payment_id(self, idempotency_key: str) -> str | None:
        return self._keys.get(idempotency_key)

    def claim_key(self, idempotency_key: str, payment_id: str) -> bool:
        if idempotency_key in self._keys:
            return False
        self._keys[idempotency_key] = payment_id
        return True


class _LegacyWalletAdapter:
    def __init__(self, legacy_wallet: Any) -> None:
        self._wallet = legacy_wallet

    def get_balance(self, wallet_id: str) -> Decimal:
        if hasattr(self._wallet, "get_balance"):
            return Decimal(str(self._wallet.get_balance(wallet_id)))
        return Decimal(str(getattr(self._wallet, "balance", 0)))

    def hold(self, wallet_id: str, amount: Decimal, payment_reference: str) -> None:
        if hasattr(self._wallet, "hold"):
            self._wallet.hold(wallet_id, amount, payment_reference)

    def release(self, wallet_id: str, amount: Decimal, payment_reference: str) -> None:
        if hasattr(self._wallet, "release"):
            self._wallet.release(wallet_id, amount, payment_reference)

    def charge(self, wallet_id: str, amount: Decimal, payment_reference: str) -> None:
        if hasattr(self._wallet, "charge"):
            self._wallet.charge(wallet_id, amount, payment_reference)


class _LegacyFraudAdapter:
    def __init__(self, fraud_chain: Any) -> None:
        self._chain = fraud_chain

    def is_allowed(self, wallet_id: str, amount: Decimal, service_code: str) -> bool:
        if hasattr(self._chain, "is_allowed"):
            return bool(self._chain.is_allowed(wallet_id, amount, service_code))
        if hasattr(self._chain, "check"):
            ctx = SimpleNamespace(
                wallet_id=wallet_id,
                amount=float(amount),
                decimal_amount=amount,
                service_code=service_code,
            )
            try:
                result = self._chain.check(ctx)
            except TypeError:
                return True
            if result is False:
                return False
            if isinstance(result, dict) and result.get("allowed") is False:
                return False
            return True
        return True


class PaymentService:
    def __init__(
        self,
        payments: PaymentRepository | None = None,
        wallets: WalletRepository | None = None,
        idempotency: IdempotencyRepository | None = None,
        fraud: FraudChecker | None = None,
        adapters: dict[str, BillerAdapter] | None = None,
        *,
        wallet: Any = None,
        fraud_chain: Any = None,
    ) -> None:
        self.payments: PaymentRepository = payments or _InMemoryPaymentRepo()
        if wallets is not None:
            self.wallets: WalletRepository = wallets
        elif wallet is not None:
            self.wallets = _LegacyWalletAdapter(wallet)
        else:
            raise TypeError("PaymentService.__init__() requires 'wallets' or 'wallet'")

        self.idempotency: IdempotencyRepository = idempotency or _InMemoryIdempotencyRepo()

        if fraud is not None:
            self.fraud: FraudChecker = fraud
        elif fraud_chain is not None:
            self.fraud = _LegacyFraudAdapter(fraud_chain)
        else:
            raise TypeError("PaymentService.__init__() requires 'fraud' or 'fraud_chain'")

        self.adapters: dict[str, BillerAdapter] = adapters if adapters is not None else {}

    def submit_payment(
        self,
        *,
        payment_id: str,
        wallet_id: str,
        amount: Decimal | float | str,
        idempotency_key: str,
        payment_reference: str | None = None,
        biller_reference: str = "",
        service_code: str = "LEGACY",
    ) -> PaymentRecord:
        existing_id = self.idempotency.get_payment_id(idempotency_key)
        if existing_id is not None:
            existing_record = self.payments.get(existing_id)
            if existing_record is not None:
                return existing_record

        claimed = self.idempotency.claim_key(idempotency_key, payment_id)
        if not claimed:
            existing_id = self.idempotency.get_payment_id(idempotency_key)
            if existing_id is not None:
                existing_record = self.payments.get(existing_id)
                if existing_record is not None:
                    return existing_record

        dec_amount = Decimal(str(amount))
        ref = payment_reference or payment_id
        record = PaymentRecord(
            payment_id=payment_id,
            payment_reference=ref,
            biller_reference=biller_reference,
            wallet_id=wallet_id,
            service_code=service_code,
            amount=dec_amount,
            state=PaymentState.INITIATED,
        )
        self.payments.save(record)

        if not self.fraud.is_allowed(wallet_id, dec_amount, service_code):
            record.failure_code = "FRAUD_REJECTED"
            record.failure_reason = "Transaction blocked by fraud check"
            record.transition(PaymentState.REJECTED)
            self.payments.save(record)
            return record

        if self.wallets.get_balance(wallet_id) < dec_amount:
            record.failure_code = "INSUFFICIENT_FUNDS"
            record.failure_reason = "Wallet balance is less than bill amount"
            record.transition(PaymentState.REJECTED)
            self.payments.save(record)
            return record

        self.wallets.hold(wallet_id, dec_amount, ref)
        record.transition(PaymentState.FUNDS_HELD)
        self.payments.save(record)

        if service_code in self.adapters:
            record.transition(PaymentState.SENT_TO_BILLER)
            self.payments.save(record)
            pay_result = self.adapters[service_code].pay(biller_reference, dec_amount)
            return self._apply_biller_outcome(record, pay_result)

        self.wallets.charge(wallet_id, dec_amount, ref)
        record.transition(PaymentState.COMPLETED)
        self.payments.save(record)
        return record

    def process_payment(
        self,
        *,
        payment_id: str,
        payment_reference: str,
        biller_reference: str,
        wallet_id: str,
        service_code: str,
        inputs: dict[str, object],
        idempotency_key: str,
    ) -> PaymentRecord:
        existing_id = self.idempotency.get_payment_id(idempotency_key)
        if existing_id is not None:
            existing_record = self.payments.get(existing_id)
            if existing_record is not None:
                return existing_record

        claimed = self.idempotency.claim_key(idempotency_key, payment_id)
        if not claimed:
            existing_id = self.idempotency.get_payment_id(idempotency_key)
            if existing_id is not None:
                existing_record = self.payments.get(existing_id)
                if existing_record is not None:
                    return existing_record

        adapter = self.adapters[service_code]
        inquiry = adapter.inquiry(service_code, inputs)
        amount = Decimal(str(inquiry.amount))

        record = PaymentRecord(
            payment_id=payment_id,
            payment_reference=payment_reference,
            biller_reference=biller_reference,
            wallet_id=wallet_id,
            service_code=service_code,
            amount=amount,
            state=PaymentState.INITIATED,
        )
        self.payments.save(record)

        if not self.fraud.is_allowed(wallet_id, amount, service_code):
            record.failure_code = "FRAUD_REJECTED"
            record.failure_reason = "Transaction blocked by fraud check"
            record.transition(PaymentState.REJECTED)
            self.payments.save(record)
            return record

        if self.wallets.get_balance(wallet_id) < amount:
            record.failure_code = "INSUFFICIENT_FUNDS"
            record.failure_reason = "Wallet balance is less than bill amount"
            record.transition(PaymentState.REJECTED)
            self.payments.save(record)
            return record

        self.wallets.hold(wallet_id, amount, payment_reference)
        record.transition(PaymentState.FUNDS_HELD)
        self.payments.save(record)

        record.transition(PaymentState.SENT_TO_BILLER)
        self.payments.save(record)

        pay_result = adapter.pay(biller_reference, amount)
        return self._apply_biller_outcome(record, pay_result)

    def handle_biller_callback(self, service_code: str, payload: dict[str, object]) -> PaymentRecord:
        adapter = self.adapters[service_code]
        biller_reference, outcome = adapter.handle_callback(payload)
        record = self.payments.get_by_biller_reference(biller_reference)
        if record is None:
            raise KeyError(f"Unknown biller_reference: {biller_reference}")

        result = PayResult(outcome=outcome)
        return self._apply_biller_outcome(record, result)

    def resolve_unknown_payment(self, payment_id: str) -> PaymentRecord:
        record = self.payments.get(payment_id)
        if record is None:
            raise KeyError(f"Unknown payment_id: {payment_id}")

        adapter = self.adapters[record.service_code]
        status = adapter.query_status(record.biller_reference)

        if status == BillerQueryStatus.CONFIRMED:
            return self._apply_biller_outcome(record, PayResult(outcome=BillerOutcome.CONFIRMED))
        if status == BillerQueryStatus.REFUSED:
            return self._apply_biller_outcome(
                record,
                PayResult(outcome=BillerOutcome.REFUSED, code="BILLER_REFUSED", reason="Refused on status query"),
            )

        self.payments.save(record)
        return record

    def _apply_biller_outcome(self, record: PaymentRecord, result: PayResult) -> PaymentRecord:
        if result.outcome == BillerOutcome.CONFIRMED:
            self.wallets.charge(record.wallet_id, record.amount, record.payment_reference)
            record.transition(PaymentState.COMPLETED)
            self.payments.save(record)
            return record

        if result.outcome == BillerOutcome.REFUSED:
            record.failure_code = result.code
            record.failure_reason = result.reason
            record.transition(PaymentState.FAILED)
            self.payments.save(record)

            self.wallets.release(record.wallet_id, record.amount, record.payment_reference)
            record.transition(PaymentState.REFUNDED)
            self.payments.save(record)
            return record

        if result.outcome == BillerOutcome.TIMEOUT:
            record.transition(PaymentState.UNKNOWN)
            self.payments.save(record)
            return record

        if result.outcome == BillerOutcome.ACCEPTED_PENDING:
            record.transition(PaymentState.SENT_TO_BILLER)
            self.payments.save(record)
            return record

        raise ValueError(f"Unsupported biller outcome: {result.outcome}")
