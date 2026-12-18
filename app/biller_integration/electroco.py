import hashlib
import hmac
import json
import os
from decimal import Decimal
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


def _secret() -> bytes:
    """The signing secret comes from configuration only."""
    secret = os.environ.get("ELECTROCO_SECRET")
    if not secret:
        raise BillerError("ELECTROCO_SECRET is not configured")
    return secret.encode()


def _sign(secret: bytes, data: bytes) -> str:
    return hmac.new(secret, data, hashlib.sha256).hexdigest()


def _egp_to_piasters(amount: Decimal) -> int:
    """Exact EGP -> integer piasters, integer arithmetic only (no float, no rounding)."""
    if not amount.is_finite():
        raise BillerError("amount must be a finite number")
    numerator, denominator = amount.as_integer_ratio()  # exact for any finite Decimal
    piasters, remainder = divmod(numerator * 100, denominator)
    if remainder:
        raise BillerError("amount is not a whole number of piasters")
    return piasters


def _piasters_to_egp(piasters: int) -> Decimal:
    """Exact integer piasters -> EGP; the string constructor never rounds."""
    return Decimal(f"{piasters}E-2")


class ElectroCoAdapter:
    """Reports what ElectroCo said. It never decides the payment state."""

    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    def _signed_post(self, path: str, payload: dict[str, object], secret: bytes) -> httpx.Response:
        body = json.dumps(payload, separators=(",", ":")).encode()
        return self._client.post(
            path,
            content=body,
            headers={"Content-Type": "application/json", "X-Signature": _sign(secret, body)},
        )

    def inquiry(self, service_code: str, inputs: dict[str, object]) -> BillInquiry:
        meter_number = inputs.get("meter_number")
        if not meter_number:
            raise BillerError("meter_number is required")
        secret = _secret()
        try:
            response = self._signed_post(
                "/v2/inquiry", {"meterNumber": str(meter_number)}, secret
            )
        except httpx.TransportError as exc:  # timeout, connection error
            raise BillerError("ElectroCo unreachable or timed out") from exc
        if response.status_code != 200:
            raise BillerError(f"ElectroCo inquiry returned HTTP {response.status_code}")
        try:
            data = response.json()
            raw = data["amountDuePiasters"]
            if isinstance(raw, bool) or not isinstance(raw, int):  # integers only
                raise ValueError("amountDuePiasters must be an integer")  # noqa: TRY004 - bad biller data, handled like any invalid amount
            if data.get("currencyCode") != "EGP":
                raise ValueError("currencyCode must be EGP")
            amount = _piasters_to_egp(raw)
        except (ValueError, KeyError, TypeError) as exc:
            raise BillerError("ElectroCo inquiry response is not usable") from exc
        return BillInquiry(amount=amount)

    def pay(self, biller_reference: str, amount: Decimal) -> PayResult:
        piasters = _egp_to_piasters(amount)  # BillerError before anything is sent
        secret = _secret()
        try:
            response = self._signed_post(
                "/v2/pay",
                {"paymentReference": biller_reference, "amountPiasters": piasters},
                secret,
            )
        except httpx.TransportError:  # timeout, connection error
            return PayResult(BillerOutcome.TIMEOUT)
        if response.status_code == 200:
            try:
                body = response.json()
            except ValueError:
                body = None
            state = body.get("state") if isinstance(body, dict) else None
            if state == "PAID":
                return PayResult(BillerOutcome.CONFIRMED)
            if state == "REFUSED":
                return PayResult(
                    BillerOutcome.REFUSED,
                    code=body.get("errorCode"),
                    reason=body.get("errorMessage"),
                )
        # 401, 500, 503 or any answer that is not clearly PAID or REFUSED
        return PayResult(BillerOutcome.TIMEOUT)

    def query_status(self, biller_reference: str) -> BillerQueryStatus:
        secret = _secret()
        path = f"/v2/payments/{quote(biller_reference, safe='')}"
        try:
            response = self._client.get(
                path, headers={"X-Signature": _sign(secret, path.encode())}
            )
        except httpx.TransportError as exc:  # timeout, connection error
            raise BillerError("ElectroCo unreachable or timed out") from exc
        if response.status_code == 404:
            return BillerQueryStatus.NOT_FOUND
        if response.status_code == 200:
            try:
                state = response.json().get("state")
            except (ValueError, AttributeError):
                state = None
            if state == "PAID":
                return BillerQueryStatus.CONFIRMED
        raise BillerError(f"ElectroCo status query returned HTTP {response.status_code}")

    def handle_callback(self, payload: dict[str, object]) -> tuple[str, BillerOutcome]:
        raise NotImplementedError("ElectroCo has no callbacks")