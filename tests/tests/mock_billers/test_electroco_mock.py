import time
from decimal import Decimal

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