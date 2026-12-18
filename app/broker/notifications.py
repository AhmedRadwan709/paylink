from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from app.broker.bus import InMemoryBroker

PAYMENT_COMPLETED_TOPIC = "payment.completed"
PAYMENT_FAILED_TOPIC = "payment.failed"
DEFAULT_MAX_SMS_RETRIES = 3

SmsSender = Callable[[dict[str, Any]], Any]


@dataclass
class NotificationService:
    sent_notifications: list[dict[str, Any]] = field(default_factory=list)
    sms_sender: SmsSender | None = None
    max_retries: int = DEFAULT_MAX_SMS_RETRIES
    _seen_ids: set[str] = field(default_factory=set)

    def _send_sms_with_retry(self, payload: dict[str, Any]) -> tuple[str, int, str | None]:
        attempts = max(1, self.max_retries)
        last_error: str | None = None

        for attempt in range(1, attempts + 1):
            try:
                if self.sms_sender is not None:
                    self.sms_sender(payload)
                return "delivered", attempt, None
            except (OSError, RuntimeError, ValueError, TimeoutError, ConnectionError) as exc:
                last_error = str(exc) or exc.__class__.__name__

        return "undelivered", attempts, last_error

    def handle_payment_completed(self, event: dict[str, Any]) -> bool:
        notif_id = str(
            event.get("event_id")
            or f"completed:{event.get('payment_id', '')}:{event.get('account_id', '')}"
        )
        if notif_id in self._seen_ids:
            return False
        self._seen_ids.add(notif_id)

        payload = {
            "id": notif_id,
            "channel": "sms",
            "payment_id": event.get("payment_id"),
            "account_id": event.get("account_id"),
            "amount": event.get("amount"),
            "message": f"Payment {event.get('payment_id')} completed.",
        }
        delivery_status, attempts, last_error = self._send_sms_with_retry(payload)

        record: dict[str, Any] = {
            **payload,
            "status": "completed",
            "delivery_status": delivery_status,
            "attempts": attempts,
        }
        if last_error is not None:
            record["error"] = last_error

        self.sent_notifications.append(record)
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
                "delivery_status": "not_applicable",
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
