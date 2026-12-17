import os
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

import httpx

from app.biller_integration.base import (
    BillerError,
    BillerOutcome,
    BillerQueryStatus,
    BillInquiry,
    PayResult,
)


def electroco_client() -> httpx.Client:
    """Builds the HTTP client from configuration; nothing is hard-coded."""
    return httpx.Client(
        base_url=os.environ["ELECTROCO_BASE_URL"],
        timeout=float(os.environ.get("BILLER_TIMEOUT_SECONDS", "10")),
    )


class ElectroCoAdapter:
    """Reports what ElectroCo said. It never decides the payment state."""

    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    def inquiry(self, service_code: str, inputs: dict[str, object]) -> BillInquiry:
        meter_number = inputs.get("meter_number")
        if not meter_number:
            raise BillerError("meter_number is required")
        try:
            response = self._client.post(
                "/v1/inquiry", json={"meter_number": str(meter_number)}
            )
        except httpx.TransportError as exc:  # timeout, connection error
            raise BillerError("ElectroCo unreachable or timed out") from exc
        if response.status_code != 200:
            raise BillerError(f"ElectroCo inquiry returned HTTP {response.status_code}")
        try:
            raw = response.json()["amount_due"]
            if not isinstance(raw, str):  # amounts are parsed from strings only
                raise ValueError("amount_due must be a string")  # noqa: TRY004 - bad biller data, handled like any invalid amount
            amount = Decimal(raw)
            if not amount.is_finite():
                raise ValueError("amount_due must be finite")
        except (ValueError, KeyError, TypeError, InvalidOperation) as exc:
            raise BillerError("ElectroCo inquiry response is not usable") from exc
        return BillInquiry(amount=amount)

    def pay(self, biller_reference: str, amount: Decimal) -> PayResult:
        try:
            response = self._client.post(
                "/v1/pay",
                json={"reference": biller_reference, "amount": f"{amount:.2f}"},
            )
        except httpx.TransportError:  # timeout, connection error
            return PayResult(BillerOutcome.TIMEOUT)
        if response.status_code == 200:
            try:
                body = response.json()
            except ValueError:
                body = None
            status = body.get("status") if isinstance(body, dict) else None
            if status == "PAID":
                return PayResult(BillerOutcome.CONFIRMED)
            if status == "REFUSED":
                return PayResult(
                    BillerOutcome.REFUSED,
                    code=body.get("error_code"),
                    reason=body.get("message"),
                )
        # 500, 503 or any answer that is not clearly PAID or REFUSED
        return PayResult(BillerOutcome.TIMEOUT)

    def query_status(self, biller_reference: str) -> BillerQueryStatus:
        try:
            response = self._client.get(
                f"/v1/payments/{quote(biller_reference, safe='')}"
            )
        except httpx.TransportError as exc:  # timeout, connection error
            raise BillerError("ElectroCo unreachable or timed out") from exc
        if response.status_code == 404:
            return BillerQueryStatus.NOT_FOUND
        if response.status_code == 200:
            try:
                status = response.json().get("status")
            except (ValueError, AttributeError):
                status = None
            if status == "PAID":
                return BillerQueryStatus.CONFIRMED
        raise BillerError(f"ElectroCo status query returned HTTP {response.status_code}")

    def handle_callback(self, payload: dict[str, object]) -> tuple[str, BillerOutcome]:
        raise NotImplementedError("ElectroCo has no callbacks")