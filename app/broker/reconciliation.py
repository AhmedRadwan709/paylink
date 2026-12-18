from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from app.broker.bus import InMemoryBroker

PAYMENT_COMPLETED_TOPIC = "payment.completed"
PAYMENT_FAILED_TOPIC = "payment.failed"
PAYMENT_PENDING_TOPIC = "payment.pending"

_PAID_STATUSES = frozenset({"PAID", "CONFIRMED", "COMPLETED", "SETTLED"})
_FAILED_STATUSES = frozenset({"FAILED", "REFUSED", "REJECTED", "DECLINED"})


@dataclass(frozen=True)
class ReconciliationMismatch:
    payment_id: str
    local_status: str
    biller_status: str
    severity: str
    reason: str
    amount: Decimal | None = None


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

    @staticmethod
    def _parse_amount(raw: Any) -> Decimal | None:
        if raw is None or raw == "":
            return None
        try:
            return Decimal(str(raw).strip())
        except (InvalidOperation, ValueError):
            return None

    def parse_settlement_csv(self, csv_content: str) -> list[dict[str, Any]]:
        reader = csv.DictReader(io.StringIO(csv_content))
        entries: list[dict[str, Any]] = []
        for row in reader:
            cleaned = {
                (k or "").strip().lower(): (v or "").strip()
                for k, v in row.items()
            }
            payment_id = cleaned.get("payment_id") or cleaned.get("id") or ""
            if not payment_id:
                continue
            status = (
                cleaned.get("status")
                or cleaned.get("outcome")
                or cleaned.get("state")
                or ""
            ).upper()
            entries.append(
                {
                    "payment_id": payment_id,
                    "status": status,
                    "amount": self._parse_amount(cleaned.get("amount")),
                }
            )
        return entries

    def reconcile_settlement(
        self,
        settlement_entries: list[dict[str, Any]],
        local_statuses: dict[str, str] | None = None,
    ) -> list[ReconciliationMismatch]:
        statuses: dict[str, str] = {}
        if local_statuses is not None:
            for k, v in local_statuses.items():
                statuses[str(k).strip()] = str(v).strip().upper()
        else:
            for payment_id, rec in self.records.items():
                statuses[payment_id] = str(rec.get("status", "")).strip().upper()

        mismatches: list[ReconciliationMismatch] = []
        for entry in settlement_entries:
            payment_id = str(entry.get("payment_id", "")).strip()
            if not payment_id:
                continue
            biller_status = str(entry.get("status", "")).strip().upper()
            local_status = statuses.get(payment_id, "MISSING")
            amount = entry.get("amount")
            parsed_amount = (
                amount if isinstance(amount, Decimal) else self._parse_amount(amount)
            )

            if biller_status in _PAID_STATUSES and local_status in _FAILED_STATUSES:
                mismatches.append(
                    ReconciliationMismatch(
                        payment_id=payment_id,
                        local_status=local_status,
                        biller_status=biller_status,
                        severity="HIGH",
                        reason=(
                            "Biller reports paid/confirmed while local payment is "
                            "failed/refused; support review required."
                        ),
                        amount=parsed_amount,
                    )
                )
            elif biller_status != local_status:
                mismatches.append(
                    ReconciliationMismatch(
                        payment_id=payment_id,
                        local_status=local_status,
                        biller_status=biller_status,
                        severity="MEDIUM",
                        reason=(
                            f"Status mismatch: local={local_status}, "
                            f"biller={biller_status}."
                        ),
                        amount=parsed_amount,
                    )
                )
        return mismatches

    def reconcile_settlement_csv(
        self,
        csv_content: str,
        local_statuses: dict[str, str] | None = None,
    ) -> list[ReconciliationMismatch]:
        entries = self.parse_settlement_csv(csv_content)
        return self.reconcile_settlement(entries, local_statuses=local_statuses)


def register_reconciliation_handlers(
    broker: InMemoryBroker,
    service: ReconciliationService | None = None,
) -> ReconciliationService:
    target = service or ReconciliationService()
    broker.subscribe(PAYMENT_COMPLETED_TOPIC, target.handle_completed)
    broker.subscribe(PAYMENT_FAILED_TOPIC, target.handle_failed)
    broker.subscribe(PAYMENT_PENDING_TOPIC, target.handle_pending)
    return target
