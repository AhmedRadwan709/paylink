import time
from decimal import Decimal
import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from mock_billers.electroco.app import app, payments



@pytest.fixture
def client():
    c = TestClient(app)
    c.post("/admin/reset")
    yield c
    c.post("/admin/reset")


def set_mode(client, mode):
    assert client.post("/admin/mode", json={"mode": mode}).status_code == 200


def pay(client, reference="R1", amount="350.00"):
    return client.post("/v1/pay", json={"reference": reference, "amount": amount})


# ---------- normal mode ----------

def test_normal_inquiry_known_meter(client):
    r = client.post("/v1/inquiry", json={"meter_number": "123456"})
    assert r.status_code == 200
    body = r.json()
    assert body == {"meter_number": "123456", "amount_due": "350.00", "currency": "EGP"}
    assert isinstance(body["amount_due"], str)
    assert Decimal(body["amount_due"]) == Decimal("350.00")


def test_inquiry_unknown_meter(client):
    r = client.post("/v1/inquiry", json={"meter_number": "999999"})
    assert r.status_code == 404
    assert r.json() == {"error_code": "E404", "message": "meter not found"}


def test_normal_pay(client):
    r = pay(client)
    assert r.status_code == 200
    assert r.json() == {"reference": "R1", "status": "PAID"}


def test_duplicate_pay_returns_same_result_and_stores_one_payment(client):
    first = pay(client)
    second = pay(client)
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json() == {"reference": "R1", "status": "PAID"}
    assert len(payments) == 1


def test_status_found(client):
    pay(client)
    r = client.get("/v1/payments/R1")
    assert r.status_code == 200
    assert r.json() == {"reference": "R1", "status": "PAID"}


def test_status_not_found(client):
    r = client.get("/v1/payments/UNKNOWN")
    assert r.status_code == 404
    assert r.json() == {"status": "NOT_FOUND"}


# ---------- failure modes ----------

def test_slow_mode_delays_response(client, monkeypatch):
    monkeypatch.setenv("SLOW_SECONDS", "0.2")
    set_mode(client, "slow")
    start = time.perf_counter()
    r = client.post("/v1/inquiry", json={"meter_number": "123456"})
    elapsed = time.perf_counter() - start
    assert r.status_code == 200
    assert r.json()["amount_due"] == "350.00"
    assert elapsed >= 0.2
    assert elapsed < 5  # proves the env value was used, not the 12 s default


def test_error_mode_inquiry_and_pay_return_500(client):
    set_mode(client, "error")
    expected = {"error_code": "E500", "message": "internal error"}

    r1 = client.post("/v1/inquiry", json={"meter_number": "123456"})
    assert r1.status_code == 500
    assert r1.json() == expected

    r2 = pay(client)
    assert r2.status_code == 500
    assert r2.json() == expected
    assert len(payments) == 0


def test_down_mode_all_v1_routes_return_503(client):
    set_mode(client, "down")
    assert client.post("/v1/inquiry", json={"meter_number": "123456"}).status_code == 503
    assert pay(client).status_code == 503
    assert client.get("/v1/payments/R1").status_code == 503
    # admin stays reachable so the mode can be changed back
    assert client.post("/admin/mode", json={"mode": "normal"}).status_code == 200


def test_refuse_mode_pay_is_refused(client):
    set_mode(client, "refuse")
    r = pay(client)
    assert r.status_code == 200
    assert r.json() == {
        "reference": "R1",
        "status": "REFUSED",
        "error_code": "E100",
        "message": "payment refused",
    }
    assert len(payments) == 0


# ---------- reset ----------

def test_reset_clears_payments_and_restores_normal_mode(client):
    pay(client)
    set_mode(client, "error")

    assert client.post("/admin/reset").status_code == 200

    assert client.get("/v1/payments/R1").status_code == 404
    r = client.post("/v1/inquiry", json={"meter_number": "123456"})
    assert r.status_code == 200
    assert len(payments) == 0





V2_SECRET = "test-secret"


def v2_sig(data: bytes, secret: str = V2_SECRET) -> str:
    return hmac.new(secret.encode(), data, hashlib.sha256).hexdigest()


@pytest.fixture
def v2(monkeypatch):
    monkeypatch.setenv("ELECTROCO_SECRET", V2_SECRET)
    client = TestClient(app)
    client.post("/admin/reset")
    return client


def v2_post(client, path, payload, *, signature="auto"):
    body = json.dumps(payload, separators=(",", ":")).encode()
    headers = {"Content-Type": "application/json"}
    if signature == "auto":
        headers["X-Signature"] = v2_sig(body)
    elif signature is not None:
        headers["X-Signature"] = signature
    return client.post(path, content=body, headers=headers)


def v2_get(client, path, *, signature="auto"):
    headers = {}
    if signature == "auto":
        headers["X-Signature"] = v2_sig(path.encode())
    elif signature is not None:
        headers["X-Signature"] = signature
    return client.get(path, headers=headers)


def test_v2_inquiry_returns_integer_piasters(v2):
    response = v2_post(v2, "/v2/inquiry", {"meterNumber": "123456"})
    assert response.status_code == 200
    assert response.json() == {
        "meterNumber": "123456",
        "amountDuePiasters": 35000,
        "currencyCode": "EGP",
    }
    assert type(response.json()["amountDuePiasters"]) is int


def test_v2_inquiry_unknown_meter_is_404(v2):
    response = v2_post(v2, "/v2/inquiry", {"meterNumber": "000000"})
    assert response.status_code == 404
    assert response.json()["errorCode"] == "E404"


def test_v2_pay_paid_then_status_paid(v2):
    paid = v2_post(v2, "/v2/pay", {"paymentReference": "r1", "amountPiasters": 35000})
    assert paid.json() == {"paymentReference": "r1", "state": "PAID"}
    status = v2_get(v2, "/v2/payments/r1")
    assert status.status_code == 200
    assert status.json() == {"paymentReference": "r1", "state": "PAID"}


def test_v2_pay_duplicate_returns_first_result(v2):
    v2_post(v2, "/v2/pay", {"paymentReference": "r1", "amountPiasters": 35000})
    v2.post("/admin/mode", json={"mode": "refuse"})
    again = v2_post(v2, "/v2/pay", {"paymentReference": "r1", "amountPiasters": 35000})
    assert again.json()["state"] == "PAID"


def test_v2_refuse_mode_returns_refusal_and_stores_nothing(v2):
    v2.post("/admin/mode", json={"mode": "refuse"})
    refused = v2_post(v2, "/v2/pay", {"paymentReference": "r1", "amountPiasters": 35000})
    assert refused.status_code == 200
    assert refused.json() == {
        "paymentReference": "r1",
        "state": "REFUSED",
        "errorCode": "E100",
        "errorMessage": "payment refused",
    }
    assert v2_get(v2, "/v2/payments/r1").status_code == 404


def test_v2_status_unknown_is_404_not_found(v2):
    response = v2_get(v2, "/v2/payments/nope")
    assert response.status_code == 404
    assert response.json() == {"state": "NOT_FOUND"}


@pytest.mark.parametrize(
    "call",
    [
        lambda c: v2_post(c, "/v2/inquiry", {"meterNumber": "123456"}, signature=None),
        lambda c: v2_post(
            c, "/v2/pay", {"paymentReference": "r1", "amountPiasters": 1}, signature=None
        ),
        lambda c: v2_get(c, "/v2/payments/r1", signature=None),
    ],
)
def test_v2_missing_signature_is_401(v2, call):
    assert call(v2).status_code == 401


@pytest.mark.parametrize(
    "signature",
    [
        v2_sig(b"something else"),
        v2_sig(b'{"meterNumber":"123456"}', secret="other-secret"),
        "",
        "not-hex",
    ],
)
def test_v2_wrong_signature_is_401(v2, signature):
    response = v2_post(v2, "/v2/inquiry", {"meterNumber": "123456"}, signature=signature)
    assert response.status_code == 401


def test_v2_signature_covers_exact_body(v2):
    signed = json.dumps({"paymentReference": "r1", "amountPiasters": 100}).encode()
    tampered = json.dumps({"paymentReference": "r1", "amountPiasters": 999}).encode()
    response = v2.post(
        "/v2/pay",
        content=tampered,
        headers={"Content-Type": "application/json", "X-Signature": v2_sig(signed)},
    )
    assert response.status_code == 401


def test_v2_get_signature_is_over_the_path(v2):
    assert v2_get(v2, "/v2/payments/r1").status_code == 404  # signed correctly: passes auth
    assert v2_get(v2, "/v2/payments/r1", signature=v2_sig(b"")).status_code == 401
    other = v2_sig(b"/v2/payments/r2")
    assert v2_get(v2, "/v2/payments/r1", signature=other).status_code == 401


def test_v2_signature_is_checked_before_validation(v2):
    response = v2_post(v2, "/v2/pay", {"paymentReference": "r1"}, signature=None)
    assert response.status_code == 401


def test_v2_missing_secret_config_is_500(v2, monkeypatch):
    monkeypatch.delenv("ELECTROCO_SECRET")
    assert v2_post(v2, "/v2/inquiry", {"meterNumber": "123456"}).status_code == 500


@pytest.mark.parametrize("amount", [350.5, "35000"])
def test_v2_amount_must_be_integer_piasters(v2, amount):
    response = v2_post(v2, "/v2/pay", {"paymentReference": "r1", "amountPiasters": amount})
    assert response.status_code == 422


def test_v2_error_mode_is_500_on_inquiry_and_pay(v2):
    v2.post("/admin/mode", json={"mode": "error"})
    inquiry = v2_post(v2, "/v2/inquiry", {"meterNumber": "123456"})
    pay = v2_post(v2, "/v2/pay", {"paymentReference": "r1", "amountPiasters": 1})
    assert inquiry.status_code == pay.status_code == 500
    assert pay.json()["errorCode"] == "E500"


def test_v2_down_mode_is_503_on_every_route(v2):
    v2.post("/admin/mode", json={"mode": "down"})
    assert v2_post(v2, "/v2/inquiry", {"meterNumber": "123456"}).status_code == 503
    assert v2_post(
        v2, "/v2/pay", {"paymentReference": "r1", "amountPiasters": 1}
    ).status_code == 503
    assert v2_get(v2, "/v2/payments/r1").status_code == 503


def test_v2_slow_mode_delays(v2, monkeypatch):
    monkeypatch.setenv("SLOW_SECONDS", "0.2")
    v2.post("/admin/mode", json={"mode": "slow"})
    started = time.monotonic()
    response = v2_post(v2, "/v2/inquiry", {"meterNumber": "123456"})
    assert response.status_code == 200
    assert time.monotonic() - started >= 0.2


def test_v2_admin_reset_clears_payments_and_mode(v2):
    v2_post(v2, "/v2/pay", {"paymentReference": "r1", "amountPiasters": 35000})
    v2.post("/admin/mode", json={"mode": "refuse"})
    v2.post("/admin/reset")
    assert v2_get(v2, "/v2/payments/r1").status_code == 404
    assert v2_post(
        v2, "/v2/pay", {"paymentReference": "r2", "amountPiasters": 1}
    ).json()["state"] == "PAID"


def test_v1_unaffected_by_v2(v2):
    # v1 needs no signature and keeps its own wire format and its own store
    assert v2.post("/v1/inquiry", json={"meter_number": "123456"}).json() == {
        "meter_number": "123456",
        "amount_due": "350.00",
        "currency": "EGP",
    }
    v2_post(v2, "/v2/pay", {"paymentReference": "only-v2", "amountPiasters": 100})
    assert v2.get("/v1/payments/only-v2").status_code == 404