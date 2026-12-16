import json
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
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
from app.biller_integration.electroco import ElectroCoAdapter, electroco_client
from mock_billers.electroco.app import app, payments

BASE_URL = "http://electroco.test"


class InProcessTransport(httpx.BaseTransport):
    """Runs each request against the FastAPI app in-process (no network) and
    honours the client's read timeout, which TestClient alone does not."""

    def __init__(self, asgi_app):
        self._app_client = TestClient(asgi_app)
        self._pool = ThreadPoolExecutor(max_workers=4)

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        headers = {
            k: v for k, v in request.headers.items() if k.lower() != "content-length"
        }
        future = self._pool.submit(
            self._app_client.request,
            request.method,
            str(request.url),
            content=request.read(),
            headers=headers,
        )
        timeout = request.extensions.get("timeout", {}).get("read")
        try:
            result = future.result(timeout=timeout)
        except FutureTimeout:
            raise httpx.ReadTimeout("in-process read timeout", request=request)
        return httpx.Response(
            result.status_code,
            headers={"content-type": result.headers.get("content-type", "")},
            content=result.content,
        )

    def close(self) -> None:
        self._pool.shutdown(wait=True)  # lets a timed-out slow call finish


def admin(path, payload=None):
    response = TestClient(app).post(f"/admin/{path}", json=payload)
    assert response.status_code == 200


@pytest.fixture
def make_adapter():
    clients = []

    def _make(timeout=5.0):
        client = httpx.Client(
            transport=InProcessTransport(app), base_url=BASE_URL, timeout=timeout
        )
        clients.append(client)
        return ElectroCoAdapter(client)

    admin("reset")
    yield _make
    for client in clients:
        client.close()
    admin("reset")


@pytest.fixture
def adapter(make_adapter):
    return make_adapter()


def stub_adapter(handler):
    client = httpx.Client(transport=httpx.MockTransport(handler), base_url=BASE_URL)
    return ElectroCoAdapter(client)


def connect_error(request):
    raise httpx.ConnectError("connection refused", request=request)


def slow_and_short_timeout(make_adapter, monkeypatch):
    monkeypatch.setenv("SLOW_SECONDS", "1")
    admin("mode", {"mode": "slow"})
    return make_adapter(timeout=0.2)


# ---------- inquiry ----------

def test_inquiry_known_meter_returns_decimal_amount(adapter):
    result = adapter.inquiry("electricity", {"meter_number": "123456"})
    assert result == BillInquiry(amount=Decimal("350.00"))
    assert isinstance(result.amount, Decimal)


def test_inquiry_sends_meter_number_from_inputs():
    sent = []

    def handler(request):
        sent.append((request.url.path, json.loads(request.content)))
        return httpx.Response(
            200,
            json={"meter_number": "777", "amount_due": "10.50", "currency": "EGP"},
        )

    result = stub_adapter(handler).inquiry("electricity", {"meter_number": "777"})
    assert sent == [("/v1/inquiry", {"meter_number": "777"})]
    assert result.amount == Decimal("10.50")


def test_inquiry_unknown_meter_raises(adapter):
    with pytest.raises(BillerError):
        adapter.inquiry("electricity", {"meter_number": "999999"})


def test_inquiry_missing_meter_number_raises(adapter):
    with pytest.raises(BillerError):
        adapter.inquiry("electricity", {})


@pytest.mark.parametrize("mode", ["error", "down"])
def test_inquiry_http_error_raises(adapter, mode):
    admin("mode", {"mode": mode})
    with pytest.raises(BillerError):
        adapter.inquiry("electricity", {"meter_number": "123456"})


def test_inquiry_timeout_raises(make_adapter, monkeypatch):
    adapter = slow_and_short_timeout(make_adapter, monkeypatch)
    start = time.perf_counter()
    with pytest.raises(BillerError):
        adapter.inquiry("electricity", {"meter_number": "123456"})
    assert time.perf_counter() - start < 0.9  # the client timeout ended it, not the delay


def test_inquiry_connection_error_raises():
    with pytest.raises(BillerError):
        stub_adapter(connect_error).inquiry("electricity", {"meter_number": "123456"})


@pytest.mark.parametrize(
    "payload",
    [{"amount_due": 350.0}, {"currency": "EGP"}, {"amount_due": "abc"}, {"amount_due": "NaN"}],
)
def test_inquiry_unusable_response_raises(payload):
    adapter = stub_adapter(lambda request: httpx.Response(200, json=payload))
    with pytest.raises(BillerError):
        adapter.inquiry("electricity", {"meter_number": "123456"})


# ---------- pay ----------

def test_pay_paid_is_confirmed(adapter):
    result = adapter.pay("R1", Decimal("350.00"))
    assert result == PayResult(BillerOutcome.CONFIRMED)
    assert len(payments) == 1


@pytest.mark.parametrize(
    "amount, expected",
    [(Decimal("350"), "350.00"), (Decimal("12.5"), "12.50"), (Decimal("0.1"), "0.10")],
)
def test_pay_sends_amount_as_string_with_two_decimals(amount, expected):
    sent = []

    def handler(request):
        sent.append((request.url.path, json.loads(request.content)))
        return httpx.Response(200, json={"reference": "R1", "status": "PAID"})

    result = stub_adapter(handler).pay("R1", amount)
    assert result == PayResult(BillerOutcome.CONFIRMED)
    assert sent == [("/v1/pay", {"reference": "R1", "amount": expected})]


def test_pay_refused_carries_code_and_reason(adapter):
    admin("mode", {"mode": "refuse"})
    result = adapter.pay("R1", Decimal("350.00"))
    assert result == PayResult(
        BillerOutcome.REFUSED, code="E100", reason="payment refused"
    )


@pytest.mark.parametrize("mode", ["error", "down"])
def test_pay_http_500_or_503_is_timeout(adapter, mode):
    admin("mode", {"mode": mode})
    result = adapter.pay("R1", Decimal("350.00"))
    assert result == PayResult(BillerOutcome.TIMEOUT)
    assert len(payments) == 0


def test_pay_timeout_is_timeout(make_adapter, monkeypatch):
    adapter = slow_and_short_timeout(make_adapter, monkeypatch)
    start = time.perf_counter()
    result = adapter.pay("R1", Decimal("350.00"))
    assert result == PayResult(BillerOutcome.TIMEOUT)
    assert time.perf_counter() - start < 0.9


def test_pay_connection_error_is_timeout():
    result = stub_adapter(connect_error).pay("R1", Decimal("350.00"))
    assert result == PayResult(BillerOutcome.TIMEOUT)


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, json={"status": "MAYBE"}),
        httpx.Response(200, content=b"not json"),
        httpx.Response(404, json={"status": "NOT_FOUND"}),
    ],
)
def test_pay_unusable_answer_is_timeout(response):
    result = stub_adapter(lambda request: response).pay("R1", Decimal("350.00"))
    assert result == PayResult(BillerOutcome.TIMEOUT)


# ---------- query_status ----------

def test_query_status_paid_is_confirmed(adapter):
    adapter.pay("R1", Decimal("350.00"))
    assert adapter.query_status("R1") == BillerQueryStatus.CONFIRMED


def test_query_status_404_is_not_found(adapter):
    assert adapter.query_status("NOPE") == BillerQueryStatus.NOT_FOUND


def test_query_status_down_raises(adapter):
    admin("mode", {"mode": "down"})
    with pytest.raises(BillerError):
        adapter.query_status("R1")


def test_query_status_http_500_raises():
    adapter = stub_adapter(lambda request: httpx.Response(500))
    with pytest.raises(BillerError):
        adapter.query_status("R1")


def test_query_status_timeout_raises(make_adapter, monkeypatch):
    adapter = slow_and_short_timeout(make_adapter, monkeypatch)
    start = time.perf_counter()
    with pytest.raises(BillerError):
        adapter.query_status("R1")
    assert time.perf_counter() - start < 0.9


def test_query_status_connection_error_raises():
    with pytest.raises(BillerError):
        stub_adapter(connect_error).query_status("R1")


# ---------- callback and configuration ----------

def test_handle_callback_is_not_implemented(adapter):
    with pytest.raises(NotImplementedError):
        adapter.handle_callback({"reference": "R1"})


def test_client_is_built_from_environment(monkeypatch):
    monkeypatch.setenv("ELECTROCO_BASE_URL", BASE_URL)
    monkeypatch.setenv("BILLER_TIMEOUT_SECONDS", "3")
    client = electroco_client()
    assert str(client.base_url).rstrip("/") == BASE_URL
    assert client.timeout == httpx.Timeout(3.0)
    client.close()


def test_client_timeout_defaults_to_ten_seconds(monkeypatch):
    monkeypatch.setenv("ELECTROCO_BASE_URL", BASE_URL)
    monkeypatch.delenv("BILLER_TIMEOUT_SECONDS", raising=False)
    client = electroco_client()
    assert client.timeout == httpx.Timeout(10.0)
    client.close()