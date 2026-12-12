from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class FraudContext:
    payment_id: str
    wallet_id: str
    amount: float
    metadata: dict = field(default_factory=dict)


class FraudHandler(ABC):
    def __init__(self, next_handler: "FraudHandler | None" = None) -> None:
        self._next = next_handler

    def check(self, ctx: FraudContext) -> str | None:
        reason = self._evaluate(ctx)
        if reason is not None:
            return reason
        if self._next is not None:
            return self._next.check(ctx)
        return None

    @abstractmethod
    def _evaluate(self, ctx: FraudContext) -> str | None:
        ...


class AmountLimitCheck(FraudHandler):
    def __init__(self, max_amount: float = 10_000.0, next_handler: FraudHandler | None = None) -> None:
        super().__init__(next_handler)
        self.max_amount = max_amount

    def _evaluate(self, ctx: FraudContext) -> str | None:
        if ctx.amount <= 0 or ctx.amount > self.max_amount:
            return "INVALID_OR_EXCESS_AMOUNT"
        return None


class VelocityCheck(FraudHandler):
    def __init__(self, max_recent_tx: int = 3, next_handler: FraudHandler | None = None) -> None:
        super().__init__(next_handler)
        self.max_recent_tx = max_recent_tx

    def _evaluate(self, ctx: FraudContext) -> str | None:
        recent_count = int(ctx.metadata.get("recent_tx_count", 0))
        if recent_count >= self.max_recent_tx:
            return "VELOCITY_LIMIT_EXCEEDED"
        return None
