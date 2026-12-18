import hashlib
import hmac
import json
from decimal import Decimal

import httpx
import pytest
from fastapi.testclient import TestClient

from app.biller_integration.base import (
    BillerError,
    BillerOutcome,
    BillerQueryStatus,
    BillInquiry,
    PayResult,
)
from app.biller_integration.electroco import ElectroCoAdapter
from mock_billers.electroco.app import app as mock_app

SECRET = "test-secret"
GOOD_INQUIRY = {"meterNumber": "123456", "amountDuePiasters": 35000, "currencyCode": "EGP"}
GOOD_PAID = {"paymentReference": "ref-1", "state": "PAID"}


def sign(data: bytes, secret: str = SECRET) -> str:
    return hmac.new(secret.encode(), data, hashlib.sha256).hexdigest()


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    monkeypatch.setenv("ELECTROCO_SECRET", SECRET)


@pytest.fixture
def mock():
    client = TestClient(mock_app)
    client.post("/admin/reset")
    return client


@pytest.fixture
def adapter(mock):
    return ElectroCoAdapter(mock)


def stub(status: int = 200, body=None):
    """Adapter over a canned response; returns the adapter and the requests it sent."""
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json={} if body is None else body)

    client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="http://electroco.test"
    )
    return ElectroCoAdapter(client), seen


def timing_out() -> ElectroCoAdapter:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    client = httpx.Client(
        transport=httpx.MockTransport(handler), base_url="http://electroco.test"
    )
    return ElectroCoAdapter(client)


# ---------------------------------------------------------------- inquiry

def test_inquiry_returns_decimal_egp_from_mock(adapter):
    result = adapter.inquiry("electricity", {"meter_number": "123456"})
    assert result == BillInquiry(amount=Decimal("350.00"))
    assert isinstance(result.amount, Decimal)


@pytest.mark.parametrize(
    ("piasters", "expected"),
    [
        (35050, "350.50"),
        (5, "0.05"),
        (1, "0.01"),
        (0, "0.00"),
        (123456789012345678901234567890, "1234567890123456789012345678.90"),
    ],
)
def test_inquiry_converts_piasters_exactly(piasters, expected):
    adapter, _ = stub(body={**GOOD_INQUIRY, "amountDuePiasters": piasters})
    amount = adapter.inquiry("electricity", {"meter_number": "123456"}).amount
    assert isinstance(amount, Decimal)
    assert str(amount) == expected


def test_inquiry_request_is_v2_and_signed():
    adapter, seen = stub(body=GOOD_INQUIRY)
    adapter.inquiry("electricity", {"meter_number": "123456"})
    request = seen[0]
    assert request.method == "POST"
    assert request.url.path == "/v2/inquiry"
    assert json.loads(request.content) == {"meterNumber": "123456"}
    assert request.headers["X-Signature"] == sign(request.content)


@pytest.mark.parametrize(
    "body",
    [
        {**GOOD_INQUIRY, "amountDuePiasters": "35000"},
        {**GOOD_INQUIRY, "amountDuePiasters": 350.0},
        {**GOOD_INQUIRY, "amountDuePiasters": True},
        {**GOOD_INQUIRY, "amountDuePiasters": None},
        {"meterNumber": "123456", "currencyCode": "EGP"},
        {**GOOD_INQUIRY, "currencyCode": "USD"},
        {"meterNumber": "123456", "amountDuePiasters": 35000},
        [],
    ],
)
def test_inquiry_unusable_amount_raises(body):
    adapter, _ = stub(body=body)
    with pytest.raises(BillerError):
        adapter.inquiry("electricity", {"meter_number": "123456"})


@pytest.mark.parametrize("status", [401, 404, 500, 503])
def test_inquiry_non_200_raises(status):
    adapter, _ = stub(status=status, body={"errorCode": "E"})
    with pytest.raises(BillerError):
        adapter.inquiry("electricity", {"meter_number": "123456"})


def test_inquiry_timeout_raises():
    with pytest.raises(BillerError):
        timing_out().inquiry("electricity", {"meter_number": "123456"})


@pytest.mark.parametrize("inputs", [{}, {"meter_number": ""}])
def test_inquiry_requires_meter_number(inputs):
    adapter, seen = stub(body=GOOD_INQUIRY)
    with pytest.raises(BillerError):
        adapter.inquiry("electricity", inputs)
    assert seen == []


def test_inquiry_without_secret_raises_and_sends_nothing(monkeypatch):
    monkeypatch.delenv("ELECTROCO_SECRET")
    adapter, seen = stub(body=GOOD_INQUIRY)
    with pytest.raises(BillerError):
        adapter.inquiry("electricity", {"meter_number": "123456"})
    assert seen == []


# -------------------------------------------------------------------- pay

@pytest.mark.parametrize(
    ("amount", "piasters"),
    [
        (Decimal("350.00"), 35000),
        (Decimal("350"), 35000),
        (Decimal("350.5"), 35050),
        (Decimal("0.29"), 29),      # float 0.29 * 100 would give 28.999...
        (Decimal("19.99"), 1999),
        (Decimal("1.10"), 110),
        (Decimal("0.01"), 1),
        (Decimal("1E+2"), 10000),
    ],
)
def test_pay_sends_integer_piasters_signed(amount, piasters):
    adapter, seen = stub(body=GOOD_PAID)
    assert adapter.pay("ref-1", amount) == PayResult(BillerOutcome.CONFIRMED)
    request = seen[0]
    assert request.url.path == "/v2/pay"
    sent = json.loads(request.content)
    assert sent == {"paymentReference": "ref-1", "amountPiasters": piasters}
    assert type(sent["amountPiasters"]) is int
    assert request.headers["X-Signature"] == sign(request.content)


@pytest.mark.parametrize(
    "amount",
    [
        Decimal("350.005"),
        Decimal("0.001"),
        Decimal("1E-3"),
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_pay_rejects_amount_not_whole_piasters(amount):
    adapter, seen = stub(body=GOOD_PAID)
    with pytest.raises(BillerError):
        adapter.pay("ref-1", amount)
    assert seen == []


def test_pay_confirmed_status_and_duplicate(adapter):
    assert adapter.pay("ref-1", Decimal("350.00")).outcome is BillerOutcome.CONFIRMED
    assert adapter.query_status("ref-1") is BillerQueryStatus.CONFIRMED
    assert adapter.pay("ref-1", Decimal("350.00")).outcome is BillerOutcome.CONFIRMED


def test_pay_refused_maps_code_and_reason(adapter, mock):
    mock.post("/admin/mode", json={"mode": "refuse"})
    assert adapter.pay("ref-1", Decimal("350.00")) == PayResult(
        BillerOutcome.REFUSED, code="E100", reason="payment refused"
    )


@pytest.mark.parametrize("mode", ["error", "down"])
def test_pay_error_and_down_are_timeout(adapter, mock, mode):
    mock.post("/admin/mode", json={"mode": mode})
    assert adapter.pay("ref-1", Decimal("350.00")).outcome is BillerOutcome.TIMEOUT


@pytest.mark.parametrize(
    ("status", "body"),
    [
        (500, {}),
        (503, {}),
        (401, {"detail": "invalid signature"}),
        (200, {"paymentReference": "ref-1", "state": "WEIRD"}),
        (200, []),
    ],
)
def test_pay_unclear_answer_is_timeout(status, body):
    adapter, _ = stub(status=status, body=body)
    assert adapter.pay("ref-1", Decimal("350.00")).outcome is BillerOutcome.TIMEOUT


def test_pay_transport_error_is_timeout():
    assert timing_out().pay("ref-1", Decimal("350.00")).outcome is BillerOutcome.TIMEOUT


def test_pay_without_secret_raises_and_sends_nothing(monkeypatch):
    monkeypatch.delenv("ELECTROCO_SECRET")
    adapter, seen = stub(body=GOOD_PAID)
    with pytest.raises(BillerError):
        adapter.pay("ref-1", Decimal("350.00"))
    assert seen == []


# ----------------------------------------------------------- query_status

def test_query_unknown_reference_is_not_found(adapter):
    assert adapter.query_status("nope") is BillerQueryStatus.NOT_FOUND


@pytest.mark.parametrize(
    ("reference", "path"),
    [
        ("ref-1", "/v2/payments/ref-1"),
        ("a b", "/v2/payments/a%20b"),
        ("a/b", "/v2/payments/a%2Fb"),
    ],
)
def test_query_signs_the_request_path(reference, path):
    adapter, seen = stub(status=404, body={"state": "NOT_FOUND"})
    assert adapter.query_status(reference) is BillerQueryStatus.NOT_FOUND
    request = seen[0]
    assert request.method == "GET"
    assert request.url.raw_path.decode() == path
    assert request.headers["X-Signature"] == sign(path.encode())


@pytest.mark.parametrize(
    ("status", "body"),
    [
        (500, {}),
        (503, {}),
        (401, {}),
        (200, {"paymentReference": "ref-1", "state": "WEIRD"}),
        (200, []),
    ],
)
def test_query_other_answers_raise(status, body):
    adapter, _ = stub(status=status, body=body)
    with pytest.raises(BillerError):
        adapter.query_status("ref-1")


def test_query_timeout_raises():
    with pytest.raises(BillerError):
        timing_out().query_status("ref-1")


def test_query_down_raises(adapter, mock):
    mock.post("/admin/mode", json={"mode": "down"})
    with pytest.raises(BillerError):
        adapter.query_status("ref-1")


# ------------------------------------------------------- signing, end to end

def test_wrong_secret_is_rejected_by_mock(adapter, monkeypatch):
    monkeypatch.setattr("app.biller_integration.electroco._secret", lambda: b"other")
    with pytest.raises(BillerError):
        adapter.inquiry("electricity", {"meter_number": "123456"})
    assert adapter.pay("ref-1", Decimal("350.00")).outcome is BillerOutcome.TIMEOUT
    with pytest.raises(BillerError):
        adapter.query_status("ref-1")


def test_handle_callback_not_supported(adapter):
    with pytest.raises(NotImplementedError):
        adapter.handle_callback({})