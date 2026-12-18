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


def topupnet_client() -> httpx.Client:
    """Builds the HTTP client from configuration; nothing is hard-coded."""
    return httpx.Client(
        base_url=os.environ["TOPUPNET_BASE_URL"],
        timeout=float(os.environ.get("BILLER_TIMEOUT_SECONDS", "10")),
    )


def _json_object(response: httpx.Response) -> dict | None:
    """The response body as a JSON object, or None if it is anything else."""
    try:
        body = response.json()
    except ValueError:
        return None
    return body if isinstance(body, dict) else None


class TopUpNetAdapter:
    """Reports what TopUpNet said. It never decides the payment state."""

    def __init__(self, client: httpx.Client) -> None:
        self._client = client
        # TopUpNet has no live inquiry and pay() does not receive the phone,
        # so the phone of the last valid inquiry is remembered here.
        self._phone: str | None = None

    def inquiry(self, service_code: str, inputs: dict[str, object]) -> BillInquiry:
        self._phone = None  # an invalid inquiry must not leave an old phone behind
        phone = inputs.get("phone")
        if not isinstance(phone, str) or not phone.strip():
            raise BillerError("phone is required")
        raw = inputs.get("amount")
        if not isinstance(raw, str):  # amounts are parsed from strings only
            raise BillerError("amount must be a string")
        try:
            amount = Decimal(raw.strip())
        except InvalidOperation as exc:
            raise BillerError("amount is not a decimal") from exc
        if not amount.is_finite() or amount <= 0:
            raise BillerError("amount must be a positive decimal")
        self._phone = phone.strip()
        return BillInquiry(amount=amount)

    def pay(self, biller_reference: str, amount: Decimal) -> PayResult:
        if self._phone is None:
            raise BillerError("phone not known: call inquiry first")
        callback_url = os.environ.get("TOPUPNET_CALLBACK_URL")
        if not callback_url:
            raise BillerError("TOPUPNET_CALLBACK_URL is not set")
        try:
            response = self._client.post(
                "/v1/topup",
                json={
                    "reference": biller_reference,
                    "phone": self._phone,
                    "amount": f"{amount:.2f}",
                    "callback_url": callback_url,
                },
            )
        except httpx.TransportError:  # timeout, connection error
            return PayResult(BillerOutcome.TIMEOUT)
        body = _json_object(response)
        if (
            response.status_code == 202
            and body is not None
            and body.get("status") == "ACCEPTED"
        ):
            return PayResult(BillerOutcome.ACCEPTED_PENDING)
        if response.status_code == 422:  # the biller clearly did not take it
            body = body or {}
            return PayResult(
                BillerOutcome.REFUSED,
                code=body.get("error_code"),
                reason=body.get("message"),
            )
        # 5xx, any other status, or a body that is not clearly ACCEPTED
        return PayResult(BillerOutcome.TIMEOUT)

    def query_status(self, biller_reference: str) -> BillerQueryStatus:
        try:
            response = self._client.get(
                f"/v1/topup/{quote(biller_reference, safe='')}"
            )
        except httpx.TransportError as exc:  # timeout, connection error
            raise BillerError("TopUpNet unreachable or timed out") from exc
        if response.status_code == 404:
            return BillerQueryStatus.NOT_FOUND
        if response.status_code == 200:
            status = (_json_object(response) or {}).get("status")
            if status == "SUCCESS":
                return BillerQueryStatus.CONFIRMED
            if status == "FAILED":
                return BillerQueryStatus.REFUSED
            if status == "ACCEPTED":
                raise BillerError("TopUpNet top-up is still pending")
        raise BillerError(
            f"TopUpNet status query gave no usable answer (HTTP {response.status_code})"
        )

    def handle_callback(self, payload: dict[str, object]) -> tuple[str, BillerOutcome]:
        if not isinstance(payload, dict):
            raise BillerError("callback payload must be an object")
        reference = payload.get("reference")
        if not isinstance(reference, str) or not reference.strip():
            raise BillerError("callback reference is missing")
        status = payload.get("status")
        if status == "success":
            return reference, BillerOutcome.CONFIRMED
        if status == "failed":
            return reference, BillerOutcome.REFUSED
        raise BillerError("callback status is not recognised")