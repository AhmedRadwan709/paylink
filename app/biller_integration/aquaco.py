import os
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation

import httpx

from app.biller_integration.base import (
    BillerError,
    BillerOutcome,
    BillerQueryStatus,
    BillInquiry,
    PayResult,
)

XML_HEADERS = {"Content-Type": "text/xml"}


def aquaco_client() -> httpx.Client:
    """Builds the HTTP client from configuration; nothing is hard-coded."""
    return httpx.Client(
        base_url=os.environ["AQUACO_BASE_URL"],
        timeout=float(os.environ.get("BILLER_TIMEOUT_SECONDS", "10")),
    )


def _request_body(tag: str, fields: list[tuple[str, str]]) -> bytes:
    root = ET.Element(tag)
    for name, text in fields:
        ET.SubElement(root, name).text = text
    return ET.tostring(root)


class AquaCoAdapter:
    """Reports what AquaCo said. It never decides the payment state."""

    def __init__(self, client: httpx.Client) -> None:
        self._client = client
        # PayBill needs an account number that pay() does not receive, so the
        # account of the last successful inquiry is remembered here.
        self._account_number: str | None = None

    def _send(self, operation: str, tag: str, fields: list[tuple[str, str]]) -> ET.Element:
        """Returns the root of a readable HTTP 200 answer, else raises BillerError."""
        try:
            response = self._client.post(
                f"/v1/soap/{operation}",
                content=_request_body(tag, fields),
                headers=XML_HEADERS,
            )
        except httpx.TransportError as exc:  # timeout, connection error
            raise BillerError("AquaCo unreachable or timed out") from exc
        if response.status_code != 200:
            raise BillerError(f"AquaCo {operation} returned HTTP {response.status_code}")
        try:
            return ET.fromstring(response.content)
        except ET.ParseError as exc:
            raise BillerError(f"AquaCo {operation} returned unreadable XML") from exc

    def inquiry(self, service_code: str, inputs: dict[str, object]) -> BillInquiry:
        account = inputs.get("account_number")
        if not account:
            raise BillerError("account_number is required")
        root = self._send("GetBill", "GetBillRequest", [("AccountNo", str(account))])
        if root.tag != "GetBillResponse":  # a Fault, or something unexpected
            raise BillerError(
                f"AquaCo GetBill answered {root.findtext('FaultCode') or root.tag}"
            )
        try:
            amount = Decimal((root.findtext("AmountDue") or "").strip())
        except InvalidOperation as exc:
            raise BillerError("AquaCo AmountDue is not a decimal") from exc
        if not amount.is_finite():
            raise BillerError("AquaCo AmountDue is not finite")
        self._account_number = str(account)
        return BillInquiry(amount=amount)

    def pay(self, biller_reference: str, amount: Decimal) -> PayResult:
        if self._account_number is None:
            raise BillerError("account number unknown: call inquiry first")
        try:
            root = self._send(
                "PayBill",
                "PayBillRequest",
                [
                    ("TxnRef", biller_reference),
                    ("AccountNo", self._account_number),
                    ("Amount", f"{amount:.2f}"),
                ],
            )
        except BillerError:  # timeout, connection error, HTTP 5xx, unreadable XML
            return PayResult(BillerOutcome.TIMEOUT)
        if root.tag == "Fault":  # the biller clearly did not take the payment
            return PayResult(
                BillerOutcome.REFUSED,
                code=root.findtext("FaultCode"),
                reason=root.findtext("FaultText"),
            )
        if root.tag == "PayBillResponse":
            result = root.findtext("Result")
            if result == "OK":
                return PayResult(BillerOutcome.CONFIRMED)
            if result == "FAIL":
                return PayResult(
                    BillerOutcome.REFUSED,
                    code=root.findtext("ErrCode"),
                    reason=root.findtext("ErrText"),
                )
        return PayResult(BillerOutcome.TIMEOUT)  # any other answer is not usable

    def query_status(self, biller_reference: str) -> BillerQueryStatus:
        root = self._send("QueryTxn", "QueryTxnRequest", [("TxnRef", biller_reference)])
        if root.tag == "QueryTxnResponse":
            result = root.findtext("Result")
            if result == "OK":
                return BillerQueryStatus.CONFIRMED
            if result == "NOTFOUND":
                return BillerQueryStatus.NOT_FOUND
        raise BillerError(
            f"AquaCo QueryTxn answered {root.findtext('FaultCode') or root.tag}"
        )

    def handle_callback(self, payload: dict[str, object]) -> tuple[str, BillerOutcome]:
        raise NotImplementedError("AquaCo has no callbacks")