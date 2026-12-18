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
from app.biller_integration.topupnet import TopUpNetAdapter, topupnet_client
from mock_billers.topupnet.app import app, pending, topups

BASE_URL = "http://topupnet.test"
CALLBACK_URL = "http://paylink.test/callbacks/topupnet"
PHONE = "01012345678"

TRANSPORT_ERRORS = [httpx.ReadTimeout, httpx.ConnectTimeout, httpx.ConnectError]


class InProcessTransport(httpx.BaseTransport):
    """Runs each request against the FastAPI app in-process (no network)."""

    def __init__(self, asgi_app):
        self._app_client = TestClient(asgi_app)

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        headers = {
            k: v for k, v in request.headers.items() if k.lower() != "content-length"
        }
        result = self._app_client.request(
            request.method, str(request.url), content=request.read(), headers=headers
        )
        return httpx.Response(
            result.status_code,
            headers={"content-type": result.headers.get("content-type", "")},
            content=result.content,
        )


@pytest.fixture(autouse=True)
def callbacks(monkeypatch):
    """Replaces the mock's send_callback with a recording fake (no real network)."""
    recorded = []
    monkeypatch.setattr(
        "mock_billers.topupnet.app.send_callback",
        lambda url, payload: recorded.append((url, payload)),
    )
    return recorded


@pytest.fixture(autouse=True)
def callback_env(monkeypatch):
    monkeypatch.setenv("TOPUPNET_CALLBACK_URL", CALLBACK_URL)


def admin(path, payload=None):
    response = TestClient(app).post(f"/admin/{path}", json=payload)
    assert response.status_code == 200


def inquire(adapter, phone=PHONE, amount="50.00"):
    return adapter.inquiry("topup", {"phone": phone, "amount": amount})


@pytest.fixture
def adapter():
    admin("reset")
    client = httpx.Client(
        transport=InProcessTransport(app), base_url=BASE_URL, timeout=5.0
    )
    yield TopUpNetAdapter(client)
    client.close()
    admin("reset")


@pytest.fixture
def ready(adapter):
    """An adapter that has done an inquiry, so pay knows the phone."""
    inquire(adapter)
    return adapter


def stub_adapter(handler):
    client = httpx.Client(transport=httpx.MockTransport(handler), base_url=BASE_URL)
    return TopUpNetAdapter(client)


def ready_stub(handler):
    adapter = stub_adapter(handler)
    inquire(adapter)  # makes no HTTP call, so the handler is not involved
    return adapter


def json_response(status, payload):
    return httpx.Response(status, json=payload)


def raising(exc_type):
    def handler(request):
        raise exc_type("simulated", request=request)

    return handler


# ---------- inquiry ----------

@pytest.mark.parametrize("raw", ["50.00", "50", "0.50"])
def test_inquiry_valid_input_returns_decimal_amount_without_http(raw):
    requests = []
    adapter = stub_adapter(lambda r: requests.append(r) or httpx.Response(500))
    result = adapter.inquiry("topup", {"phone": PHONE, "amount": raw})
    assert result == BillInquiry(amount=Decimal(raw))
    assert isinstance(result.amount, Decimal)
    assert requests == []


@pytest.mark.parametrize(
    "inputs",
    [
        {},
        {"amount": "50.00"},
        {"phone": PHONE},
        {"phone": "", "amount": "50.00"},
        {"phone": "   ", "amount": "50.00"},
        {"phone": 1012345678, "amount": "50.00"},
        {"phone": PHONE, "amount": 50},
        {"phone": PHONE, "amount": 50.0},
        {"phone": PHONE, "amount": ""},
        {"phone": PHONE, "amount": "abc"},
        {"phone": PHONE, "amount": "0"},
        {"phone": PHONE, "amount": "0.00"},
        {"phone": PHONE, "amount": "-5.00"},
        {"phone": PHONE, "amount": "NaN"},
        {"phone": PHONE, "amount": "Infinity"},
    ],
)
def test_inquiry_invalid_input_raises(inputs):
    adapter = stub_adapter(lambda request: httpx.Response(500))
    with pytest.raises(BillerError):
        adapter.inquiry("topup", inputs)


def test_each_inquiry_replaces_the_remembered_phone():
    sent = []

    def handler(request):
        sent.append(json.loads(request.content)["phone"])
        return json_response(202, {"reference": "R1", "status": "ACCEPTED"})

    adapter = stub_adapter(handler)
    inquire(adapter, phone="01011111111")
    inquire(adapter, phone="01022222222")
    adapter.pay("R1", Decimal("50.00"))
    assert sent == ["01022222222"]


def test_invalid_inquiry_clears_the_remembered_phone():
    requests = []
    adapter = ready_stub(lambda r: requests.append(r) or httpx.Response(500))
    with pytest.raises(BillerError):
        inquire(adapter, amount="abc")
    with pytest.raises(BillerError):
        adapter.pay("R1", Decimal("50.00"))
    assert requests == []


# ---------- pay ----------

def test_pay_accepted_is_accepted_pending(ready, callbacks):
    result = ready.pay("R1", Decimal("50.00"))
    assert result == PayResult(BillerOutcome.ACCEPTED_PENDING)
    assert topups["R1"]["status"] == "ACCEPTED"
    assert topups["R1"]["phone"] == PHONE
    assert topups["R1"]["amount"] == Decimal("50.00")
    assert topups["R1"]["callback_url"] == CALLBACK_URL
    assert callbacks == []  # nothing is confirmed until the callback arrives


@pytest.mark.parametrize(
    "amount, expected",
    [(Decimal("50"), "50.00"), (Decimal("12.5"), "12.50"), (Decimal("0.1"), "0.10")],
)
def test_pay_sends_json_with_phone_callback_url_and_two_decimals(amount, expected):
    sent = []

    def handler(request):
        sent.append((request.method, request.url.path, json.loads(request.content)))
        return json_response(202, {"reference": "R1", "status": "ACCEPTED"})

    result = ready_stub(handler).pay("R1", amount)
    assert result == PayResult(BillerOutcome.ACCEPTED_PENDING)
    assert sent == [
        (
            "POST",
            "/v1/topup",
            {
                "reference": "R1",
                "phone": PHONE,
                "amount": expected,
                "callback_url": CALLBACK_URL,
            },
        )
    ]
    assert isinstance(sent[0][2]["amount"], str)


def test_pay_same_reference_twice_is_accepted_pending_both_times(ready, callbacks):
    first = ready.pay("R1", Decimal("50.00"))
    second = ready.pay("R1", Decimal("50.00"))
    assert first == second == PayResult(BillerOutcome.ACCEPTED_PENDING)
    assert len(topups) == 1
    assert len(pending) == 1
    admin("flush")
    assert len(callbacks) == 1


def test_pay_rejected_by_biller_is_refused_with_code_and_reason(ready):
    result = ready.pay("R1", Decimal("0.00"))  # the mock rejects non-positive amounts
    assert result == PayResult(BillerOutcome.REFUSED, code="T400", reason="bad request")
    assert len(topups) == 0


@pytest.mark.parametrize("content", [b"not json", b"[]", b"{}"])
def test_pay_422_without_usable_body_is_refused_without_codes(content):
    adapter = ready_stub(lambda request: httpx.Response(422, content=content))
    assert adapter.pay("R1", Decimal("50.00")) == PayResult(BillerOutcome.REFUSED)


@pytest.mark.parametrize("mode", ["error", "down"])
def test_pay_http_500_or_503_is_timeout(ready, mode):
    admin("mode", {"mode": mode})
    assert ready.pay("R1", Decimal("50.00")) == PayResult(BillerOutcome.TIMEOUT)
    assert len(topups) == 0


@pytest.mark.parametrize("exc_type", TRANSPORT_ERRORS)
def test_pay_timeout_or_connection_error_is_timeout(exc_type):
    adapter = ready_stub(raising(exc_type))
    assert adapter.pay("R1", Decimal("50.00")) == PayResult(BillerOutcome.TIMEOUT)


@pytest.mark.parametrize(
    "status, content",
    [
        (202, b"not json"),
        (202, b"[]"),
        (202, b'{"reference": "R1"}'),
        (202, b'{"reference": "R1", "status": "MAYBE"}'),
        (200, b'{"reference": "R1", "status": "ACCEPTED"}'),
        (404, b'{"status": "NOT_FOUND"}'),
        (502, b""),
    ],
)
def test_pay_unusable_answer_is_timeout(status, content):
    adapter = ready_stub(lambda request: httpx.Response(status, content=content))
    assert adapter.pay("R1", Decimal("50.00")) == PayResult(BillerOutcome.TIMEOUT)


def test_pay_without_inquiry_raises_and_sends_nothing():
    requests = []
    adapter = stub_adapter(lambda r: requests.append(r) or httpx.Response(202))
    with pytest.raises(BillerError):
        adapter.pay("R1", Decimal("50.00"))
    assert requests == []


@pytest.mark.parametrize("value", [None, ""])
def test_pay_without_callback_url_raises_and_sends_nothing(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("TOPUPNET_CALLBACK_URL")
    else:
        monkeypatch.setenv("TOPUPNET_CALLBACK_URL", value)
    requests = []
    adapter = ready_stub(lambda r: requests.append(r) or httpx.Response(202))
    with pytest.raises(BillerError):
        adapter.pay("R1", Decimal("50.00"))
    assert requests == []


# ---------- query_status ----------

def test_query_status_success_is_confirmed(ready):
    ready.pay("R1", Decimal("50.00"))
    admin("flush")
    assert ready.query_status("R1") == BillerQueryStatus.CONFIRMED


def test_query_status_failed_status_is_refused(ready):
    admin("outcome", {"outcome": "failed"})
    ready.pay("R1", Decimal("50.00"))
    admin("flush")
    assert ready.query_status("R1") == BillerQueryStatus.REFUSED


def test_query_status_404_is_not_found(adapter):
    assert adapter.query_status("NOPE") == BillerQueryStatus.NOT_FOUND


def test_query_status_still_accepted_raises(ready):
    ready.pay("R1", Decimal("50.00"))  # no flush: the biller has not finished
    with pytest.raises(BillerError):
        ready.query_status("R1")


def test_query_status_down_raises(adapter):
    admin("mode", {"mode": "down"})
    with pytest.raises(BillerError):
        adapter.query_status("R1")


@pytest.mark.parametrize("status", [500, 502, 503])
def test_query_status_http_5xx_raises(status):
    adapter = stub_adapter(lambda request: httpx.Response(status))
    with pytest.raises(BillerError):
        adapter.query_status("R1")


@pytest.mark.parametrize("exc_type", TRANSPORT_ERRORS)
def test_query_status_timeout_or_connection_error_raises(exc_type):
    with pytest.raises(BillerError):
        stub_adapter(raising(exc_type)).query_status("R1")


@pytest.mark.parametrize(
    "status, content",
    [
        (200, b"not json"),
        (200, b"[]"),
        (200, b"{}"),
        (200, b'{"reference": "R1", "status": "MAYBE"}'),
        (200, b'{"reference": "R1", "status": "success"}'),
        (400, b""),
        (401, b'{"status": "SUCCESS"}'),
    ],
)
def test_query_status_unusable_answer_raises(status, content):
    adapter = stub_adapter(lambda request: httpx.Response(status, content=content))
    with pytest.raises(BillerError):
        adapter.query_status("R1")


# ---------- handle_callback ----------

@pytest.mark.parametrize(
    "outcome, expected",
    [("success", BillerOutcome.CONFIRMED), ("failed", BillerOutcome.REFUSED)],
)
def test_handle_callback_accepts_what_the_mock_sends(ready, callbacks, outcome, expected):
    admin("outcome", {"outcome": outcome})
    ready.pay("R1", Decimal("50.00"))
    admin("flush")
    assert callbacks == [(CALLBACK_URL, {"reference": "R1", "status": outcome})]
    assert ready.handle_callback(callbacks[0][1]) == ("R1", expected)


def test_duplicate_callbacks_give_identical_results(ready, callbacks):
    admin("duplicate", {"enabled": True})
    ready.pay("R1", Decimal("50.00"))
    admin("flush")
    assert len(callbacks) == 2
    results = [ready.handle_callback(payload) for _, payload in callbacks]
    assert results == [("R1", BillerOutcome.CONFIRMED)] * 2


@pytest.mark.parametrize(
    "payload, expected",
    [
        ({"reference": "R1", "status": "success"}, ("R1", BillerOutcome.CONFIRMED)),
        ({"reference": "R1", "status": "failed"}, ("R1", BillerOutcome.REFUSED)),
        (
            {"reference": "R2", "status": "success", "extra": 1},
            ("R2", BillerOutcome.CONFIRMED),
        ),
    ],
)
def test_handle_callback_maps_status_to_outcome(payload, expected):
    adapter = stub_adapter(lambda request: httpx.Response(500))
    assert adapter.handle_callback(payload) == expected


def test_handle_callback_makes_no_http_call_and_keeps_no_state():
    requests = []
    adapter = stub_adapter(lambda r: requests.append(r) or httpx.Response(500))
    first = adapter.handle_callback({"reference": "R1", "status": "success"})
    again = adapter.handle_callback({"reference": "R1", "status": "success"})
    other = adapter.handle_callback({"reference": "R1", "status": "failed"})
    assert first == again == ("R1", BillerOutcome.CONFIRMED)
    assert other == ("R1", BillerOutcome.REFUSED)  # nothing remembered between calls
    assert requests == []


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        "success",
        {},
        {"reference": "R1"},
        {"status": "success"},
        {"reference": "", "status": "success"},
        {"reference": "   ", "status": "success"},
        {"reference": 123, "status": "success"},
        {"reference": "R1", "status": "SUCCESS"},
        {"reference": "R1", "status": "pending"},
        {"reference": "R1", "status": ""},
        {"reference": "R1", "status": None},
    ],
)
def test_handle_callback_invalid_payload_raises(payload):
    adapter = stub_adapter(lambda request: httpx.Response(500))
    with pytest.raises(BillerError):
        adapter.handle_callback(payload)


# ---------- configuration ----------

def test_client_is_built_from_environment(monkeypatch):
    monkeypatch.setenv("TOPUPNET_BASE_URL", BASE_URL)
    monkeypatch.setenv("BILLER_TIMEOUT_SECONDS", "3")
    client = topupnet_client()
    assert str(client.base_url).rstrip("/") == BASE_URL
    assert client.timeout == httpx.Timeout(3.0)
    client.close()


def test_client_timeout_defaults_to_ten_seconds(monkeypatch):
    monkeypatch.setenv("TOPUPNET_BASE_URL", BASE_URL)
    monkeypatch.delenv("BILLER_TIMEOUT_SECONDS", raising=False)
    client = topupnet_client()
    assert client.timeout == httpx.Timeout(10.0)
    client.close()