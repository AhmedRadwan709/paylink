from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.broker.bus import InMemoryBroker

PAYMENT_COMPLETED_TOPIC = "payment.completed"
PAYMENT_FAILED_TOPIC = "payment.failed"
PAYMENT_PENDING_TOPIC = "payment.pending"


@dataclass
class ReconciliationService:
    records: dict[str, dict[str, Any]] = field(default_factory=dict)
    _seen_ids: set[str] = field(default_factory=set)

    def _record_event(self, event: dict[str, Any], status: str) -> bool:
        payment_id = str(event.get("payment_id", ""))
        event_id = str(event.get("event_id") or f"{status}:{payment_id}")
        if not payment_id or event_id in self._seen_ids:
            return False
        self._seen_ids.add(event_id)
        self.records[payment_id] = {
            "payment_id": payment_id,
            "status": status,
            "amount": event.get("amount"),
            "reason": event.get("reason"),
        }
        return True

    def handle_completed(self, event: dict[str, Any]) -> bool:
        return self._record_event(event, "CONFIRMED")

    def handle_failed(self, event: dict[str, Any]) -> bool:
        return self._record_event(event, "REFUSED")

    def handle_pending(self, event: dict[str, Any]) -> bool:
        return self._record_event(event, "ACCEPTED_PENDING")


def register_reconciliation_handlers(
    broker: InMemoryBroker,
    service: ReconciliationService | None = None,
) -> ReconciliationService:
    target = service or ReconciliationService()
    broker.subscribe(PAYMENT_COMPLETED_TOPIC, target.handle_completed)
    broker.subscribe(PAYMENT_FAILED_TOPIC, target.handle_failed)
    broker.subscribe(PAYMENT_PENDING_TOPIC, target.handle_pending)
    return target
