import logging
from decimal import Decimal

import pytest

from app.payments.processor import (
    BillerOutcome,
    PaymentService,
    PaymentState,
    PayResult,
    _InMemoryWallets,
)


class SpyWallets(_InMemoryWallets):
    """In-memory wallets that also record which money movements happened."""

    def __init__(self, balances):
        super().__init__(balances)
        self.calls: list[str] = []

    def release(self, *args, **kwargs):
        self.calls.append("release")
        return super().release(*args, **kwargs)

    def charge(self, *args, **kwargs):
        self.calls.append("charge")
        return super().charge(*args, **kwargs)

    def is_held(self, payment_id: str) -> bool:
        return payment_id in self._holds


class FakeBiller:
    """Stands in for a biller adapter: returns or raises what the test needs."""

    def __init__(self, *, outcome=None, raises=None):
        self.outcome = outcome
        self.raises = raises

    def pay(self, record):
        if self.raises is not None:
            raise self.raises
        return PayResult(outcome=self.outcome)

    def inquire(self, inquiry):
        raise AssertionError("not used in these tests")


def make_service(biller):
    wallets = SpyWallets({"w1": Decimal("1000.00")})
    return PaymentService(wallets=wallets, adapters=biller), wallets


@pytest.mark.parametrize(
    "biller",
    [
        FakeBiller(outcome=BillerOutcome.TIMEOUT),
        FakeBiller(raises=TimeoutError()),
    ],
    ids=["adapter-returns-timeout", "adapter-raises-timeout"],
)
def test_case2_timeout_makes_payment_unknown_and_keeps_money_held(biller):
    service, wallets = make_service(biller)

    record = service.process_payment("p1", "w1", "352.50", "key-1")

    assert record.state is PaymentState.UNKNOWN
    assert service.get_payment("p1").state is PaymentState.UNKNOWN
    assert wallets.balance("w1") == Decimal("647.50")
    assert wallets.is_held("p1")  # still held, not released
    assert wallets.calls == []  # no release (no refund) and no charge


def test_case3_refusal_fails_payment_and_releases_hold():
    service, wallets = make_service(FakeBiller(outcome=BillerOutcome.REFUSED))

    record = service.process_payment("p1", "w1", "352.50", "key-1")

    assert [state for state, _ in record.history] == [
        PaymentState.INITIATED,
        PaymentState.FUNDS_HELD,
        PaymentState.SENT_TO_BILLER,
        PaymentState.FAILED,
        PaymentState.REFUNDED,
    ]
    assert wallets.balance("w1") == Decimal("1000.00")  # money back
    assert not wallets.is_held("p1")
    assert wallets.calls == ["release"]  # released once, never charged


def test_case6_duplicate_success_callback_completes_once_and_is_logged(caplog):
    service, wallets = make_service(FakeBiller(outcome=BillerOutcome.ACCEPTED_PENDING))
    pending = service.process_payment("p1", "w1", "352.50", "key-1")
    assert pending.state is PaymentState.SENT_TO_BILLER

    first = service.handle_biller_callback("p1", BillerOutcome.CONFIRMED)
    with caplog.at_level(logging.INFO):
        second = service.handle_biller_callback("p1", BillerOutcome.CONFIRMED)

    assert first.state is PaymentState.COMPLETED
    assert second is first
    assert [state for state, _ in first.history].count(PaymentState.COMPLETED) == 1
    assert wallets.calls == ["charge"]  # one charge, not two
    assert wallets.balance("w1") == Decimal("647.50")
    assert not wallets.is_held("p1")
    assert "duplicate callback" in caplog.text.lower()  # fails until step 2
    assert "p1" in caplog.text