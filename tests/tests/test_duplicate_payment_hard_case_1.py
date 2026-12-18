from app.fraud.chain import AmountLimitCheck, VelocityCheck
from app.payments.processor import PaymentService, PaymentStateName


class FakeWallet:
    def __init__(self, balance: float) -> None:
        self.balance = balance
        self.held: dict[str, float] = {}
        self.charges_count = 0

    def get_balance(self, wallet_id: str) -> float:
        return self.balance

    def hold(self, wallet_id: str, amount: float, idempotency_key: str) -> str:
        if idempotency_key in self.held:
            return f"hold-{idempotency_key}"
        self.balance -= amount
        self.held[idempotency_key] = amount
        return f"hold-{idempotency_key}"

    def release(self, wallet_id: str, hold_id: str, idempotency_key: str) -> None:
        pass

    def charge(self, wallet_id: str, hold_id: str, amount: float, idempotency_key: str) -> None:
        self.charges_count += 1


def test_hard_case_1_duplicate_payment_request_is_idempotent():
    wallet = FakeWallet(balance=1000.0)
    fraud_chain = AmountLimitCheck(max_amount=5000.0, next_handler=VelocityCheck(max_recent_tx=5))
    service = PaymentService(wallet=wallet, fraud_chain=fraud_chain)

    first = service.submit_payment(
        payment_id="pay-1",
        wallet_id="w-1",
        amount=250.0,
        idempotency_key="idem-key-001",
    )
    second = service.submit_payment(
        payment_id="pay-1-retry",
        wallet_id="w-1",
        amount=250.0,
        idempotency_key="idem-key-001",
    )

    assert first.state == PaymentStateName.COMPLETED
    assert second.state == PaymentStateName.COMPLETED
    assert first.payment_id == second.payment_id
    assert wallet.charges_count == 1
    assert wallet.balance == 750.0
