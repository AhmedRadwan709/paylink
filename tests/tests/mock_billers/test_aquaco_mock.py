import time
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from mock_billers.aquaco.app import app, payments


@pytest.fixture(autouse=True)
def fast_env(monkeypatch):
    monkeypatch.setenv("MIN_DELAY", "0")
    monkeypatch.setenv("MAX_DELAY", "0")
    monkeypatch.setenv("SLOW_SECONDS", "0")


@pytest.fixture
def client():
    c = TestClient(app)
    c.post("/admin/reset")
    yield c
    c.post("/admin/reset")


def set_mode(client, mode):
    assert client.post("/admin/mode", json={"mode": mode}).status_code == 200


def send(client, route, body):
    return client.post(
        f"/v1/soap/{route}", content=body, headers={"Content-Type": "text/xml"}
    )


def get_bill(client, account="987654"):
    return send(
        client, "GetBill",
        f"<GetBillRequest><AccountNo>{account}</AccountNo></GetBillRequest>",
    )


def pay_bill(client, txn="T1", account="987654", amount="120.00"):
    return send(
        client, "PayBill",
        f"<PayBillRequest><TxnRef>{txn}</TxnRef><AccountNo>{account}</AccountNo>"
        f"<Amount>{amount}</Amount></PayBillRequest>",
    )


def query_txn(client, txn="T1"):
    return send(
        client, "QueryTxn",
        f"<QueryTxnRequest><TxnRef>{txn}</TxnRef></QueryTxnRequest>",
    )


def fields(response):
    """Parse an XML response into (root tag, {child tag: text})."""
    root = ET.fromstring(response.text)
    return root.tag, {child.tag: child.text for child in root}


# ---------- normal mode ----------

def test_normal_get_bill(client):
    r = get_bill(client)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/xml")
    tag, data = fields(r)
    assert tag == "GetBillResponse"
    assert data == {"AccountNo": "987654", "AmountDue": "120.00", "Currency": "EGP"}


def test_unknown_account_returns_fault_with_http_200(client):
    r = get_bill(client, account="000000")
    assert r.status_code == 200
    tag, data = fields(r)
    assert tag == "Fault"
    assert data == {"FaultCode": "A404", "FaultText": "account not found"}


def test_pay_bill_success(client):
    r = pay_bill(client)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/xml")
    tag, data = fields(r)
    assert tag == "PayBillResponse"
    assert data == {"TxnRef": "T1", "Result": "OK"}
    assert len(payments) == 1


def test_pay_bill_above_bill_is_refused_and_not_stored(client):
    r = pay_bill(client, amount="120.01")
    assert r.status_code == 200
    tag, data = fields(r)
    assert tag == "PayBillResponse"
    assert data == {
        "TxnRef": "T1",
        "Result": "FAIL",
        "ErrCode": "A201",
        "ErrText": "amount exceeds bill",
    }
    assert len(payments) == 0
    assert fields(query_txn(client))[1]["Result"] == "NOTFOUND"


@pytest.mark.parametrize("amount", ["120.00", "119.99", "50.00"])
def test_pay_bill_equal_or_lower_amount_accepted(client, amount):
    tag, data = fields(pay_bill(client, amount=amount))
    assert tag == "PayBillResponse"
    assert data == {"TxnRef": "T1", "Result": "OK"}
    assert len(payments) == 1


def test_duplicate_txn_ref_stores_one_payment(client):
    first = pay_bill(client)
    second = pay_bill(client)
    assert first.status_code == second.status_code == 200
    assert fields(first) == fields(second) == (
        "PayBillResponse", {"TxnRef": "T1", "Result": "OK"},
    )
    assert len(payments) == 1


def test_query_txn_found(client):
    pay_bill(client)
    tag, data = fields(query_txn(client))
    assert tag == "QueryTxnResponse"
    assert data == {"TxnRef": "T1", "Result": "OK"}


def test_query_txn_missing(client):
    r = query_txn(client, txn="NOPE")
    assert r.status_code == 200
    tag, data = fields(r)
    assert tag == "QueryTxnResponse"
    assert data == {"TxnRef": "NOPE", "Result": "NOTFOUND"}


# ---------- delays and failure modes ----------

def test_normal_mode_delay_is_read_from_environment(client, monkeypatch):
    monkeypatch.setenv("MIN_DELAY", "0.2")
    monkeypatch.setenv("MAX_DELAY", "0.2")
    start = time.perf_counter()
    r = get_bill(client)
    elapsed = time.perf_counter() - start
    assert r.status_code == 200
    assert elapsed >= 0.19  # 0.2 s minus 10 ms timer granularity
    assert elapsed < 5


def test_slow_mode_waits_slow_seconds(client, monkeypatch):
    monkeypatch.setenv("SLOW_SECONDS", "0.2")
    set_mode(client, "slow")
    start = time.perf_counter()
    r = get_bill(client)
    elapsed = time.perf_counter() - start
    assert r.status_code == 200
    assert fields(r)[1]["AmountDue"] == "120.00"
    assert elapsed >= 0.19  # 0.2 s minus 10 ms timer granularity
    assert elapsed < 5  # proves the env value was used, not the 12 s default


def test_error_mode_get_bill_and_pay_bill_return_500(client):
    set_mode(client, "error")
    expected = ("Fault", {"FaultCode": "A500", "FaultText": "internal error"})

    r1 = get_bill(client)
    assert r1.status_code == 500
    assert r1.headers["content-type"].startswith("text/xml")
    assert fields(r1) == expected

    r2 = pay_bill(client)
    assert r2.status_code == 500
    assert fields(r2) == expected
    assert len(payments) == 0


def test_down_mode_all_v1_routes_return_503(client):
    set_mode(client, "down")
    assert get_bill(client).status_code == 503
    assert pay_bill(client).status_code == 503
    assert query_txn(client).status_code == 503
    # admin stays reachable so the mode can be changed back
    assert client.post("/admin/mode", json={"mode": "normal"}).status_code == 200

# ---------- input handling (A400) ----------

BAD_REQUEST = ("Fault", {"FaultCode": "A400", "FaultText": "bad request"})


@pytest.mark.parametrize("route", ["GetBill", "PayBill", "QueryTxn"])
def test_malformed_xml_returns_a400_and_stores_nothing(client, route):
    r = send(client, route, "<GetBillRequest><AccountNo>987654</AccountNo>")  # not closed
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/xml")
    assert fields(r) == BAD_REQUEST
    assert len(payments) == 0


def test_get_bill_missing_account_no_returns_a400(client):
    r = send(client, "GetBill", "<GetBillRequest></GetBillRequest>")
    assert r.status_code == 200
    assert fields(r) == BAD_REQUEST


def test_pay_bill_missing_amount_returns_a400_and_stores_nothing(client):
    r = send(
        client, "PayBill",
        "<PayBillRequest><TxnRef>T1</TxnRef><AccountNo>987654</AccountNo></PayBillRequest>",
    )
    assert r.status_code == 200
    assert fields(r) == BAD_REQUEST
    assert len(payments) == 0


@pytest.mark.parametrize("amount", ["abc", "12.5.0", "NaN"])
def test_pay_bill_non_numeric_amount_returns_a400_and_stores_nothing(client, amount):
    r = pay_bill(client, amount=amount)
    assert r.status_code == 200
    assert fields(r) == BAD_REQUEST
    assert len(payments) == 0
# ---------- reset ----------

def test_reset_clears_payments_and_restores_normal_mode(client):
    pay_bill(client)
    set_mode(client, "error")

    assert client.post("/admin/reset").status_code == 200

    assert len(payments) == 0
    assert fields(query_txn(client))[1]["Result"] == "NOTFOUND"
    assert get_bill(client).status_code == 200  # mode is back to normal