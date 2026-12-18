from __future__ import annotations

import importlib
import logging
import threading
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from types import SimpleNamespace
from typing import Any, Protocol

logger = logging.getLogger(__name__)


class PaymentState(StrEnum):
    INITIATED = "INITIATED"
    FUNDS_HELD = "FUNDS_HELD"
    SENT_TO_BILLER = "SENT_TO_BILLER"
    COMPLETED = "COMPLETED"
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
            PaymentState.FAILED,
            PaymentState.UNKNOWN,
        }
    ),
    PaymentState.UNKNOWN: frozenset(
        {
            PaymentState.COMPLETED,
            PaymentState.FAILED,
            PaymentState.SENT_TO_BILLER,
        }
    ),
    PaymentState.FAILED: frozenset({PaymentState.REFUNDED}),
    PaymentState.COMPLETED: frozenset(),
    PaymentState.REJECTED: frozenset(),
    PaymentState.REFUNDED: frozenset(),
}

_TERMINAL_STATES = frozenset(
    {
        PaymentState.COMPLETED,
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


def _build_fraud_context(payment_id: str, wallet_id: str, amount: Decimal) -> Any:
    fallback = SimpleNamespace(
        payment_id=payment_id,
        wallet_id=wallet_id,
        amount=amount,
        service_code=None,
        metadata={},
    )
    try:
        chain_mod = importlib.import_module("app.fraud.chain")
        ctx_cls = getattr(chain_mod, "FraudContext", None)
        if callable(ctx_cls):
            for amt_value in (amount, float(amount)):
                for kwargs in (
                    {
                        "payment_id": payment_id,
                        "wallet_id": wallet_id,
                        "amount": amt_value,
                        "metadata": {},
                    },
                    {
                        "payment_id": payment_id,
                        "wallet_id": wallet_id,
                        "amount": amt_value,
                    },
                    {
                        "wallet_id": wallet_id,
                        "amount": amt_value,
                        "metadata": {},
                    },
                    {"wallet_id": wallet_id, "amount": amt_value},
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
    def check(
        self, wallet_id: str, amount: Decimal, payment_id: str | None = None
    ) -> bool: ...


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
        self._keys: dict[str, str] = {}
        self._lock = threading.Lock()

    def claim(self, key: str, payment_id: str) -> str | None:
        with self._lock:
            existing = self._keys.get(key)
            if existing is not None:
                return existing
            self._keys[key] = payment_id
            return None

    def get(self, key: str) -> str | None:
        with self._lock:
            return self._keys.get(key)


class _InMemoryPayments:
    def __init__(self) -> None:
        self._records: dict[str, PaymentRecord] = {}
        self._by_biller_ref: dict[str, PaymentRecord] = {}
        self._lock = threading.Lock()

    def save(self, record: PaymentRecord) -> None:
        with self._lock:
            self._records[record.payment_id] = record
            if record.biller_reference:
                self._by_biller_ref[record.biller_reference] = record

    def get(self, payment_id: str) -> PaymentRecord | None:
        with self._lock:
            return self._records.get(payment_id)

    def get_by_biller_reference(self, biller_reference: str) -> PaymentRecord | None:
        with self._lock:
            return self._by_biller_ref.get(biller_reference)


class _DefaultBillerAdapter:
    def pay(self, record: PaymentRecord) -> PayResult:
        return PayResult(outcome=BillerOutcome.CONFIRMED)

    def inquire(self, inquiry: BillInquiry) -> BillerQueryStatus:
        return BillerQueryStatus.NOT_FOUND


def _find_method(target: Any, names: tuple[str, ...]) -> Any:
    for name in names:
        method = getattr(target, name, None)
        if callable(method):
            return method
    return None


def _try_calls(calls: list[tuple[Any, ...]], method: Any) -> tuple[bool, Any]:
    for args in calls:
        try:
            return True, method(*args)
        except TypeError:
            continue
    return False, None


class _LegacyWalletAdapter:
    def __init__(self, wallet: Any) -> None:
        self._wallet = wallet

    def balance(self, wallet_id: str) -> Decimal:
        method = _find_method(self._wallet, ("get_balance", "balance"))
        if method is None:
            return Decimal("Infinity")
        return _to_decimal(method(wallet_id))

    def hold(
        self,
        wallet_id: str,
        amount: Decimal,
        payment_id: str,
        idempotency_key: str | None = None,
    ) -> bool | str:
        method = _find_method(self._wallet, ("hold", "hold_funds", "reserve"))
        if method is None:
            return True
        for amt in (amount, float(amount)):
            calls: list[tuple[Any, ...]] = []
            if idempotency_key is not None:
                calls.append((wallet_id, amt, idempotency_key))
                calls.append((wallet_id, amt, payment_id, idempotency_key))
            calls.append((wallet_id, amt, payment_id))
            calls.append((wallet_id, amt))
            ok, res = _try_calls(calls, method)
            if ok:
                if isinstance(res, str):
                    return res
                return res is not False
        return False

    def release(
        self,
        wallet_id: str,
        amount: Decimal,
        payment_id: str,
        idempotency_key: str | None = None,
        hold_id: str | None = None,
    ) -> None:
        method = _find_method(self._wallet, ("release", "release_hold", "unhold"))
        if method is None:
            return
        ref = hold_id or (f"hold-{idempotency_key}" if idempotency_key else payment_id)
        for amt in (amount, float(amount)):
            calls: list[tuple[Any, ...]] = []
            if idempotency_key is not None:
                calls.append((wallet_id, ref, idempotency_key))
                calls.append((wallet_id, ref, amt, idempotency_key))
                calls.append((wallet_id, amt, idempotency_key))
                calls.append((wallet_id, amt, payment_id, idempotency_key))
            calls.append((wallet_id, ref))
            calls.append((wallet_id, ref, amt))
            calls.append((wallet_id, amt, payment_id))
            calls.append((wallet_id, amt))
            ok, _ = _try_calls(calls, method)
            if ok:
                return

    def charge(
        self,
        wallet_id: str,
        amount: Decimal,
        payment_id: str,
        idempotency_key: str | None = None,
        hold_id: str | None = None,
    ) -> None:
        method = _find_method(self._wallet, ("charge", "capture", "commit", "debit"))
        if method is None:
            return
        ref = hold_id or (f"hold-{idempotency_key}" if idempotency_key else payment_id)
        for amt in (amount, float(amount)):
            calls: list[tuple[Any, ...]] = []
            if idempotency_key is not None:
                calls.append((wallet_id, ref, amt, idempotency_key))
                calls.append((wallet_id, ref, idempotency_key))
                calls.append((wallet_id, amt, idempotency_key))
                calls.append((wallet_id, amt, payment_id, idempotency_key))
            calls.append((wallet_id, ref, amt))
            calls.append((wallet_id, ref))
            calls.append((wallet_id, amt, payment_id))
            calls.append((wallet_id, amt))
            ok, _ = _try_calls(calls, method)
            if ok:
                return


def _interpret_fraud_result(result: Any) -> bool:
    if result is None:
        return True
    if isinstance(result, bool):
        return result
    if isinstance(result, str):
        return result.strip() == ""
    for attribute in ("approved", "allowed", "passed"):
        if hasattr(result, attribute):
            return bool(getattr(result, attribute))
    if isinstance(result, Mapping):
        if "allowed" in result:
            return bool(result["allowed"])
        if "approved" in result:
            return bool(result["approved"])
        if "reason" in result:
            return result["reason"] is None
    return bool(result)


class _LegacyFraudAdapter:
    def __init__(self, fraud_chain: Any) -> None:
        self._chain = fraud_chain

    def check(
        self, wallet_id: str, amount: Decimal, payment_id: str | None = None
    ) -> bool:
        method = _find_method(
            self._chain, ("check", "evaluate", "validate", "is_allowed", "run")
        )
        if method is None:
            return True
        ctx = _build_fraud_context(payment_id or "", wallet_id, amount)
        try:
            result = method(ctx)
            return _interpret_fraud_result(result)
        except TypeError:
            pass
        for amt in (amount, float(amount)):
            ok, result = _try_calls(
                [
                    (wallet_id, amt, payment_id),
                    (wallet_id, amt),
                ],
                method,
            )
            if ok:
                return _interpret_fraud_result(result)
        return True


class _AllowAllFraud:
    def check(
        self, wallet_id: str, amount: Decimal, payment_id: str | None = None
    ) -> bool:
        return True


class PaymentService:
    def __init__(
        self,
        payments: PaymentRepository | None = None,
        wallets: WalletRepository | None = None,
        idempotency: IdempotencyRepository | None = None,
        fraud: FraudChecker | None = None,
        adapters: Mapping[str, BillerAdapter] | BillerAdapter | None = None,
        *,
        wallet: Any = None,
        fraud_chain: Any = None,
    ) -> None:
        self.payments: PaymentRepository = payments or _InMemoryPayments()
        if wallets is not None:
            self.wallets: WalletRepository = wallets
        elif wallet is not None:
            self.wallets = _LegacyWalletAdapter(wallet)
        else:
            self.wallets = _InMemoryWallets()
        self.idempotency: IdempotencyRepository = idempotency or _InMemoryIdempotency()
        if fraud is not None:
            self.fraud: FraudChecker = fraud
        elif fraud_chain is not None:
            self.fraud = _LegacyFraudAdapter(fraud_chain)
        else:
            self.fraud = _AllowAllFraud()
        self._default_adapter: BillerAdapter = _DefaultBillerAdapter()
        self._adapters: Mapping[str, BillerAdapter] | BillerAdapter | None = adapters
        self._lock = threading.RLock()

    def _adapter_for(self, service_code: str | None) -> BillerAdapter:
        adapters = self._adapters
        if adapters is None:
            return self._default_adapter
        if isinstance(adapters, Mapping):
            if service_code is not None and service_code in adapters:
                return adapters[service_code]
            return adapters.get("default", self._default_adapter)
        return adapters

    def _find_record_for_callback(
        self, candidate_id: str | None, biller_ref: str | None
    ) -> PaymentRecord | None:
        if candidate_id:
            record = self.payments.get(candidate_id)
            if record is not None:
                return record
        if biller_ref:
            get_by_ref = getattr(self.payments, "get_by_biller_reference", None)
            if callable(get_by_ref):
                return get_by_ref(biller_ref)
        return None

    def process_payment(
        self,
        payment_id: str,
        wallet_id: str,
        amount: Decimal | float | str,
        idempotency_key: str,
        payment_reference: str | None = None,
        biller_reference: str | None = None,
        service_code: str | None = None,
    ) -> PaymentRecord:
        value = _to_decimal(amount)
        with self._lock:
            existing_id = self.idempotency.claim(idempotency_key, payment_id)
            if existing_id is not None:
                existing = self.payments.get(existing_id)
                if existing is not None:
                    return existing
            record = PaymentRecord(
                payment_id=payment_id,
                wallet_id=wallet_id,
                amount=value,
                idempotency_key=idempotency_key,
                payment_reference=payment_reference,
                biller_reference=biller_reference,
                service_code=service_code,
            )
            self.payments.save(record)

            if not self.fraud.check(wallet_id, value, payment_id):
                record.transition(PaymentState.REJECTED)
                self.payments.save(record)
                return record

            if self.wallets.balance(wallet_id) < value:
                record.transition(PaymentState.REJECTED)
                self.payments.save(record)
                return record

            hold_res = self.wallets.hold(wallet_id, value, payment_id, idempotency_key)
            if hold_res is False:
                record.transition(PaymentState.REJECTED)
                self.payments.save(record)
                return record
            if isinstance(hold_res, str):
                record.hold_id = hold_res

            record.transition(PaymentState.FUNDS_HELD)
            record.transition(PaymentState.SENT_TO_BILLER)
            self.payments.save(record)

            adapter = self._adapter_for(service_code)
            try:
                result = adapter.pay(record)
                outcome = result.outcome
            except TimeoutError:
                outcome = BillerOutcome.TIMEOUT

            return self._apply_biller_outcome(record, outcome)

    def submit_payment(
        self,
        payment_id: str,
        wallet_id: str,
        amount: Decimal | float | str,
        idempotency_key: str,
        payment_reference: str | None = None,
        biller_reference: str | None = None,
        service_code: str | None = None,
    ) -> PaymentRecord:
        return self.process_payment(
            payment_id=payment_id,
            wallet_id=wallet_id,
            amount=amount,
            idempotency_key=idempotency_key,
            payment_reference=payment_reference,
            biller_reference=biller_reference,
            service_code=service_code,
        )

    def get_payment(self, payment_id: str) -> PaymentRecord | None:
        return self.payments.get(payment_id)

    def handle_biller_callback(
        self, payment_id: str, outcome: BillerOutcome | str | Mapping[str, Any]
    ) -> PaymentRecord:
        biller_ref: str | None = None
        if isinstance(outcome, Mapping):
            payload = outcome
            target_id = payload.get("payment_id") or payload.get("payment_reference")
            biller_ref = (
                str(payload["biller_reference"])
                if payload.get("biller_reference") is not None
                else None
            )
            raw_outcome = payload.get("outcome", payload.get("status"))
            resolved_id: str | None = str(target_id) if target_id is not None else payment_id
        else:
            raw_outcome = outcome
            resolved_id = payment_id
        parsed = _coerce_outcome(raw_outcome)
        with self._lock:
            record = self._find_record_for_callback(resolved_id, biller_ref)
            if record is None:
                raise KeyError(resolved_id or biller_ref or "")
            if record.state in _TERMINAL_STATES:
                logger.info(
                    "Duplicate callback ignored for payment_id=%s state=%s",
                    record.payment_id,
                    record.state,
                )
                return record
            return self._apply_biller_outcome(record, parsed)

    def resolve_unknown_payment(self, payment_id: str) -> PaymentRecord:
        with self._lock:
            record = self.payments.get(payment_id)
            if record is None:
                raise KeyError(payment_id)
            if record.state != PaymentState.UNKNOWN:
                return record
            inquiry = BillInquiry(
                payment_id=record.payment_id,
                biller_reference=record.biller_reference,
                service_code=record.service_code,
                amount=record.amount,
                payment_reference=record.payment_reference,
            )
            status = self._adapter_for(record.service_code).inquire(inquiry)
            if status == BillerQueryStatus.CONFIRMED:
                outcome = BillerOutcome.CONFIRMED
            else:
                outcome = BillerOutcome.REFUSED
            return self._apply_biller_outcome(record, outcome)

    def _apply_biller_outcome(
        self, record: PaymentRecord, outcome: BillerOutcome
    ) -> PaymentRecord:
        if outcome == BillerOutcome.CONFIRMED:
            self.wallets.charge(
                record.wallet_id,
                record.amount,
                record.payment_id,
                record.idempotency_key,
                record.hold_id,
            )
            record.transition(PaymentState.COMPLETED)
        elif outcome == BillerOutcome.REFUSED:
            record.transition(PaymentState.FAILED)
            self.wallets.release(
                record.wallet_id,
                record.amount,
                record.payment_id,
                record.idempotency_key,
                record.hold_id,
            )
            record.transition(PaymentState.REFUNDED)
        elif outcome == BillerOutcome.TIMEOUT:
            record.transition(PaymentState.UNKNOWN)
        else:
            record.transition(PaymentState.SENT_TO_BILLER)
        self.payments.save(record)
        return record
