import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from decimal import Decimal

import httpx
import pytest
from fastapi.testclient import TestClient

from app.biller_integration.aquaco import AquaCoAdapter, aquaco_client
from app.biller_integration.base import (
    BillerError,
    BillerOutcome,
    BillerQueryStatus,
    BillInquiry,
    PayResult,
)
from mock_billers.aquaco.app import app, payments

BASE_URL = "http://aquaco.test"

GET_BILL_OK = (
    "<GetBillResponse><AccountNo>{account}</AccountNo>"
    "<AmountDue>{amount}</AmountDue><Currency>EGP</Currency></GetBillResponse>"
)
PAY_OK = "<PayBillResponse><TxnRef>T1</TxnRef><Result>OK</Result></PayBillResponse>"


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


@pytest.fixture(autouse=True)
def fast_env(monkeypatch):
    monkeypatch.setenv("MIN_DELAY", "0")
    monkeypatch.setenv("MAX_DELAY", "0")
    monkeypatch.setenv("SLOW_SECONDS", "0")


def admin(path, payload=None):
    response = TestClient(app).post(f"/admin/{path}", json=payload)
    assert response.status_code == 200


@pytest.fixture
def make_adapter(fast_env):
    clients = []

    def _make(timeout=5.0):
        client = httpx.Client(
            transport=InProcessTransport(app), base_url=BASE_URL, timeout=timeout
        )
        clients.append(client)
        return AquaCoAdapter(client)

    admin("reset")
    yield _make
    for client in clients:
        client.close()
    admin("reset")


@pytest.fixture
def adapter(make_adapter):
    return make_adapter()


@pytest.fixture
def paying_adapter(adapter):
    """An adapter that has already done an inquiry, so pay knows the account."""
    adapter.inquiry("water", {"account_number": "987654"})
    return adapter


def xml_response(status, text):
    return httpx.Response(
        status, content=text.encode(), headers={"content-type": "text/xml"}
    )


def stub_adapter(handler):
    client = httpx.Client(transport=httpx.MockTransport(handler), base_url=BASE_URL)
    return AquaCoAdapter(client)


def paying_stub(pay_handler, account="987654"):
    """A stub whose GetBill works, so pay can be tested in isolation."""

    def handler(request):
        if request.url.path.endswith("/GetBill"):
            return xml_response(200, GET_BILL_OK.format(account=account, amount="120.00"))
        return pay_handler(request)

    adapter = stub_adapter(handler)
    adapter.inquiry("water", {"account_number": account})
    return adapter


def connect_error(request):
    raise httpx.ConnectError("connection refused", request=request)


def go_slow(monkeypatch):
    monkeypatch.setenv("SLOW_SECONDS", "1")
    admin("mode", {"mode": "slow"})


# ---------- inquiry ----------

def test_inquiry_known_account_returns_decimal_amount(adapter):
    result = adapter.inquiry("water", {"account_number": "987654"})
    assert result == BillInquiry(amount=Decimal("120.00"))
    assert isinstance(result.amount, Decimal)


def test_inquiry_sends_account_number_as_xml():
    sent = []

    def handler(request):
        sent.append(
            (request.url.path, request.headers["content-type"], ET.fromstring(request.content))
        )
        return xml_response(200, GET_BILL_OK.format(account="777", amount="10.50"))

    result = stub_adapter(handler).inquiry("water", {"account_number": "777"})
    path, content_type, root = sent[0]
    assert path == "/v1/soap/GetBill"
    assert content_type.startswith("text/xml")
    assert root.tag == "GetBillRequest"
    assert root.findtext("AccountNo") == "777"
    assert result.amount == Decimal("10.50")


def test_inquiry_unknown_account_fault_raises(adapter):
    with pytest.raises(BillerError):
        adapter.inquiry("water", {"account_number": "000000"})  # Fault A404, HTTP 200


def test_inquiry_missing_account_number_raises(adapter):
    with pytest.raises(BillerError):
        adapter.inquiry("water", {})


@pytest.mark.parametrize("mode", ["error", "down"])
def test_inquiry_http_error_raises(adapter, mode):
    admin("mode", {"mode": mode})
    with pytest.raises(BillerError):
        adapter.inquiry("water", {"account_number": "987654"})


def test_inquiry_timeout_raises(make_adapter, monkeypatch):
    adapter = make_adapter(timeout=0.2)
    go_slow(monkeypatch)
    start = time.perf_counter()
    with pytest.raises(BillerError):
        adapter.inquiry("water", {"account_number": "987654"})
    assert time.perf_counter() - start < 0.9  # the client timeout ended it, not the delay


def test_inquiry_connection_error_raises():
    with pytest.raises(BillerError):
        stub_adapter(connect_error).inquiry("water", {"account_number": "987654"})


@pytest.mark.parametrize(
    "text",
    [
        "not xml at all",
        "<Other/>",
        "<GetBillResponse><AccountNo>987654</AccountNo></GetBillResponse>",
        GET_BILL_OK.format(account="987654", amount="abc"),
        GET_BILL_OK.format(account="987654", amount="NaN"),
        GET_BILL_OK.format(account="987654", amount=""),
    ],
)
def test_inquiry_unusable_xml_raises(text):
    adapter = stub_adapter(lambda request: xml_response(200, text))
    with pytest.raises(BillerError):
        adapter.inquiry("water", {"account_number": "987654"})


# ---------- pay ----------

@pytest.mark.parametrize("amount", [Decimal("120.00"), Decimal("50.00")])
def test_pay_ok_is_confirmed(paying_adapter, amount):
    result = paying_adapter.pay("T1", amount)
    assert result == PayResult(BillerOutcome.CONFIRMED)
    assert len(payments) == 1


@pytest.mark.parametrize(
    "amount, expected",
    [(Decimal("120"), "120.00"), (Decimal("12.5"), "12.50"), (Decimal("0.1"), "0.10")],
)
def test_pay_sends_xml_with_account_and_two_decimals(amount, expected):
    sent = []

    def pay_handler(request):
        sent.append(
            (request.url.path, request.headers["content-type"], ET.fromstring(request.content))
        )
        return xml_response(200, PAY_OK)

    result = paying_stub(pay_handler).pay("T1", amount)
    path, content_type, root = sent[0]
    assert result == PayResult(BillerOutcome.CONFIRMED)
    assert path == "/v1/soap/PayBill"
    assert content_type.startswith("text/xml")
    assert root.tag == "PayBillRequest"
    assert root.findtext("TxnRef") == "T1"
    assert root.findtext("AccountNo") == "987654"
    assert root.findtext("Amount") == expected


def test_pay_above_bill_is_refused_with_code_and_text(paying_adapter):
    result = paying_adapter.pay("T1", Decimal("120.01"))
    assert result == PayResult(
        BillerOutcome.REFUSED, code="A201", reason="amount exceeds bill"
    )
    assert len(payments) == 0


@pytest.mark.parametrize(
    "code, text", [("A404", "account not found"), ("A400", "bad request")]
)
def test_pay_fault_is_refused_with_fault_code_and_text(code, text):
    fault = f"<Fault><FaultCode>{code}</FaultCode><FaultText>{text}</FaultText></Fault>"
    adapter = paying_stub(lambda request: xml_response(200, fault))
    result = adapter.pay("T1", Decimal("120.00"))
    assert result == PayResult(BillerOutcome.REFUSED, code=code, reason=text)


@pytest.mark.parametrize("mode", ["error", "down"])
def test_pay_http_5xx_is_timeout(paying_adapter, mode):
    admin("mode", {"mode": mode})
    result = paying_adapter.pay("T1", Decimal("120.00"))
    assert result == PayResult(BillerOutcome.TIMEOUT)
    assert len(payments) == 0


def test_pay_timeout_is_timeout(make_adapter, monkeypatch):
    adapter = make_adapter(timeout=0.2)
    adapter.inquiry("water", {"account_number": "987654"})  # normal mode, no delay
    go_slow(monkeypatch)
    start = time.perf_counter()
    result = adapter.pay("T1", Decimal("120.00"))
    assert result == PayResult(BillerOutcome.TIMEOUT)
    assert time.perf_counter() - start < 0.9


def test_pay_connection_error_is_timeout():
    result = paying_stub(connect_error).pay("T1", Decimal("120.00"))
    assert result == PayResult(BillerOutcome.TIMEOUT)


@pytest.mark.parametrize(
    "status, text",
    [
        (200, "not xml at all"),
        (200, "<Other/>"),
        (200, "<PayBillResponse><TxnRef>T1</TxnRef></PayBillResponse>"),
        (
            200,
            "<PayBillResponse><TxnRef>T1</TxnRef><Result>MAYBE</Result></PayBillResponse>",
        ),
        (404, ""),
        (502, ""),
    ],
)
def test_pay_unusable_answer_is_timeout(status, text):
    adapter = paying_stub(lambda request: xml_response(status, text))
    result = adapter.pay("T1", Decimal("120.00"))
    assert result == PayResult(BillerOutcome.TIMEOUT)


def test_pay_without_inquiry_raises_and_sends_nothing():
    sent = []
    adapter = stub_adapter(lambda request: sent.append(request) or xml_response(200, PAY_OK))
    with pytest.raises(BillerError):
        adapter.pay("T1", Decimal("120.00"))
    assert sent == []


# ---------- query_status ----------

def test_query_status_ok_is_confirmed(paying_adapter):
    paying_adapter.pay("T1", Decimal("120.00"))
    assert paying_adapter.query_status("T1") == BillerQueryStatus.CONFIRMED


def test_query_status_notfound_is_not_found(adapter):
    assert adapter.query_status("NOPE") == BillerQueryStatus.NOT_FOUND


def test_query_status_fault_raises():
    fault = "<Fault><FaultCode>A400</FaultCode><FaultText>bad request</FaultText></Fault>"
    adapter = stub_adapter(lambda request: xml_response(200, fault))
    with pytest.raises(BillerError):
        adapter.query_status("T1")


def test_query_status_down_raises(adapter):
    admin("mode", {"mode": "down"})
    with pytest.raises(BillerError):
        adapter.query_status("T1")


def test_query_status_http_500_raises():
    adapter = stub_adapter(lambda request: xml_response(500, ""))
    with pytest.raises(BillerError):
        adapter.query_status("T1")


def test_query_status_timeout_raises(make_adapter, monkeypatch):
    adapter = make_adapter(timeout=0.2)
    go_slow(monkeypatch)
    start = time.perf_counter()
    with pytest.raises(BillerError):
        adapter.query_status("T1")
    assert time.perf_counter() - start < 0.9


def test_query_status_connection_error_raises():
    with pytest.raises(BillerError):
        stub_adapter(connect_error).query_status("T1")


@pytest.mark.parametrize(
    "text",
    [
        "not xml at all",
        "<Other/>",
        "<QueryTxnResponse><TxnRef>T1</TxnRef><Result>MAYBE</Result></QueryTxnResponse>",
        "<QueryTxnResponse><TxnRef>T1</TxnRef></QueryTxnResponse>",
    ],
)
def test_query_status_unusable_xml_raises(text):
    adapter = stub_adapter(lambda request: xml_response(200, text))
    with pytest.raises(BillerError):
        adapter.query_status("T1")


# ---------- callback and configuration ----------

def test_handle_callback_is_not_implemented(adapter):
    with pytest.raises(NotImplementedError):
        adapter.handle_callback({"TxnRef": "T1"})


def test_client_is_built_from_environment(monkeypatch):
    monkeypatch.setenv("AQUACO_BASE_URL", BASE_URL)
    monkeypatch.setenv("BILLER_TIMEOUT_SECONDS", "3")
    client = aquaco_client()
    assert str(client.base_url).rstrip("/") == BASE_URL
    assert client.timeout == httpx.Timeout(3.0)
    client.close()


def test_client_timeout_defaults_to_ten_seconds(monkeypatch):
    monkeypatch.setenv("AQUACO_BASE_URL", BASE_URL)
    monkeypatch.delenv("BILLER_TIMEOUT_SECONDS", raising=False)
    client = aquaco_client()
    assert client.timeout == httpx.Timeout(10.0)
    client.close()