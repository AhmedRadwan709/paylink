from app.broker.bus import InMemoryBroker
from app.broker.notifications import (
    PAYMENT_COMPLETED_TOPIC,
    PAYMENT_FAILED_TOPIC,
    NotificationService,
    register_notification_handlers,
)
from app.broker.reconciliation import (
    PAYMENT_PENDING_TOPIC,
    ReconciliationService,
    register_reconciliation_handlers,
)


def test_broker_publish_and_deduplication():
    broker = InMemoryBroker()
    received = []
    broker.subscribe(PAYMENT_COMPLETED_TOPIC, received.append)

    event = {"event_id": "evt-1", "payment_id": "pay-1", "amount": 100}
    assert broker.publish(PAYMENT_COMPLETED_TOPIC, event, event_id="evt-1") is True
    assert broker.publish(PAYMENT_COMPLETED_TOPIC, event, event_id="evt-1") is False
    assert len(received) == 1


def test_notification_service_deduplication():
    broker = InMemoryBroker()
    service = register_notification_handlers(broker, NotificationService())

    event = {
        "event_id": "n-1",
        "payment_id": "pay-1",
        "account_id": "acc-1",
        "amount": 50,
    }
    assert broker.publish(PAYMENT_COMPLETED_TOPIC, event, event_id="n-1") is True
    assert broker.publish(PAYMENT_COMPLETED_TOPIC, event, event_id="n-1") is False
    assert len(service.sent_notifications) == 1

    fail_event = {
        "event_id": "n-2",
        "payment_id": "pay-2",
        "account_id": "acc-1",
        "reason": "declined",
    }
    broker.publish(PAYMENT_FAILED_TOPIC, fail_event, event_id="n-2")
    assert service.sent_notifications[-1]["status"] == "failed"


def test_reconciliation_service_states_and_dedup():
    broker = InMemoryBroker()
    service = register_reconciliation_handlers(broker, ReconciliationService())

    broker.publish(
        PAYMENT_PENDING_TOPIC,
        {"event_id": "r-1", "payment_id": "pay-9", "amount": 200},
        event_id="r-1",
    )
    assert service.records["pay-9"]["status"] == "ACCEPTED_PENDING"

    broker.publish(
        PAYMENT_COMPLETED_TOPIC,
        {"event_id": "r-2", "payment_id": "pay-9", "amount": 200},
        event_id="r-2",
    )
    assert service.records["pay-9"]["status"] == "CONFIRMED"

    assert service.handle_completed({"event_id": "r-2", "payment_id": "pay-9"}) is False
