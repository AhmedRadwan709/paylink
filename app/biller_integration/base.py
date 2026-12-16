from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Protocol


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


class BillerError(Exception):
    """Raised when a biller cannot give a usable answer (for example a failed inquiry)."""


class BillerAdapter(Protocol):
    def inquiry(self, service_code: str, inputs: dict[str, object]) -> BillInquiry: ...
    def pay(self, biller_reference: str, amount: Decimal) -> PayResult: ...
    def query_status(self, biller_reference: str) -> BillerQueryStatus: ...
    def handle_callback(self, payload: dict[str, object]) -> tuple[str, BillerOutcome]: ...