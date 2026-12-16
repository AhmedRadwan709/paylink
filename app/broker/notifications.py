from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.broker.bus import InMemoryBroker

PAYMENT_COMPLETED_TOPIC = "payment.completed"
PAYMENT_FAILED_TOPIC = "payment.failed"


@dataclass
class NotificationService:
    sent_notifications: list[dict[str, Any]] = field(default_factory=list)
    _seen_ids: set[str] = field(default_factory=set)

    def handle_payment_completed(self, event: dict[str, Any]) -> bool:
        notif_id = str(
            event.get("event_id")
            or f"completed:{event.get('payment_id', '')}:{event.get('account_id', '')}"
        )
        if notif_id in self._seen_ids:
            return False
        self._seen_ids.add(notif_id)

        self.sent_notifications.append(
            {
                "id": notif_id,
                "status": "completed",
                "payment_id": event.get("payment_id"),
                "account_id": event.get("account_id"),
                "amount": event.get("amount"),
                "message": f"Payment {event.get('payment_id')} completed.",
            }
        )
        return True

    def handle_payment_failed(self, event: dict[str, Any]) -> bool:
        notif_id = str(
            event.get("event_id")
            or f"failed:{event.get('payment_id', '')}:{event.get('account_id', '')}"
        )
        if notif_id in self._seen_ids:
            return False
        self._seen_ids.add(notif_id)

        self.sent_notifications.append(
            {
                "id": notif_id,
                "status": "failed",
                "payment_id": event.get("payment_id"),
                "account_id": event.get("account_id"),
                "reason": event.get("reason", "unknown"),
                "message": f"Payment {event.get('payment_id')} failed.",
            }
        )
        return True


def register_notification_handlers(
    broker: InMemoryBroker,
    service: NotificationService | None = None,
) -> NotificationService:
    target = service or NotificationService()
    broker.subscribe(PAYMENT_COMPLETED_TOPIC, target.handle_payment_completed)
    broker.subscribe(PAYMENT_FAILED_TOPIC, target.handle_payment_failed)
    return target
