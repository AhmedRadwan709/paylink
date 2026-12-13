from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from mock_billers.topupnet.app import app, pending, topups

URL = "http://host/callback"


@pytest.fixture(autouse=True)
def calls(monkeypatch):
    """Replaces send_callback with a recording fake (no real network calls)."""
    recorded = []
    monkeypatch.setattr(
        "mock_billers.topupnet.app.send_callback",
        lambda url, payload: recorded.append((url, payload)),
    )
    return recorded


@pytest.fixture
def client(calls):
    c = TestClient(app)
    c.post("/admin/reset")
    yield c
    c.post("/admin/reset")


def body(**overrides):
    data = {
        "reference": "R1",
        "phone": "01012345678",
        "amount": "50.00",
        "callback_url": URL,
    }
    data.update(overrides)
    return data


def topup(client, **overrides):
    return client.post("/v1/topup", json=body(**overrides))


def status(client, reference="R1"):
    return client.get(f"/v1/topup/{reference}")


def admin(client, path, payload=None):
    r = client.post(f"/admin/{path}", json=payload)
    assert r.status_code == 200
    return r


def flush(client):
    admin(client, "flush")


BAD_REQUEST = {"error_code": "T400", "message": "bad request"}


# ---------- normal flow ----------

def test_topup_accepted_reply_without_waiting_for_callback(client, calls):
    r = topup(client)
    assert r.status_code == 202
    assert r.json() == {"reference": "R1", "status": "ACCEPTED"}
    assert isinstance(topups["R1"]["amount"], Decimal)
    assert topups["R1"]["amount"] == Decimal("50.00")
    assert calls == []  # no callback before flush


def test_status_accepted_then_success_after_flush(client):
    topup(client)
    r1 = status(client)
    assert r1.status_code == 200
    assert r1.json() == {"reference": "R1", "status": "ACCEPTED"}

    flush(client)
    r2 = status(client)
    assert r2.status_code == 200
    assert r2.json() == {"reference": "R1", "status": "SUCCESS"}


def test_outcome_failed(client, calls):
    admin(client, "outcome", {"outcome": "failed"})
    topup(client)
    flush(client)
    assert status(client).json() == {"reference": "R1", "status": "FAILED"}
    assert calls == [(URL, {"reference": "R1", "status": "failed"})]


def test_outcome_applies_to_later_topups_only(client, calls):
    topup(client, reference="R1")
    admin(client, "outcome", {"outcome": "failed"})
    topup(client, reference="R2")
    flush(client)
    assert status(client, "R1").json()["status"] == "SUCCESS"
    assert status(client, "R2").json()["status"] == "FAILED"
    assert calls == [
        (URL, {"reference": "R1", "status": "success"}),
        (URL, {"reference": "R2", "status": "failed"}),
    ]


def test_one_callback_after_flush(client, calls):
    topup(client)
    flush(client)
    assert calls == [(URL, {"reference": "R1", "status": "success"})]
    flush(client)  # nothing pending any more
    assert len(calls) == 1


def test_duplicate_enabled_sends_two_identical_callbacks(client, calls):
    admin(client, "duplicate", {"enabled": True})
    topup(client)
    flush(client)
    expected = (URL, {"reference": "R1", "status": "success"})
    assert calls == [expected, expected]
    assert status(client).json()["status"] == "SUCCESS"


def test_duplicate_reference_queues_one_callback(client, calls):
    first = topup(client)
    second = topup(client)
    assert first.status_code == second.status_code == 202
    assert first.json() == second.json() == {"reference": "R1", "status": "ACCEPTED"}
    assert len(topups) == 1
    assert len(pending) == 1

    flush(client)
    assert len(calls) == 1

    third = topup(client)  # after the flush: same first reply, nothing queued
    assert third.status_code == 202
    assert third.json() == {"reference": "R1", "status": "ACCEPTED"}
    flush(client)
    assert len(calls) == 1


def test_unknown_reference_returns_404(client):
    r = status(client, "NOPE")
    assert r.status_code == 404
    assert r.json() == {"status": "NOT_FOUND"}


# ---------- validation ----------

@pytest.mark.parametrize("amount", ["abc", "", "0", "0.00", "-5.00", "NaN", "Infinity", 50.0])
def test_invalid_amount_returns_422_and_stores_nothing(client, calls, amount):
    r = topup(client, amount=amount)
    assert r.status_code == 422
    assert r.json() == BAD_REQUEST
    assert len(topups) == 0
    assert len(pending) == 0
    flush(client)
    assert calls == []


@pytest.mark.parametrize("phone", ["", "   "])
def test_empty_phone_returns_422_and_stores_nothing(client, phone):
    r = topup(client, phone=phone)
    assert r.status_code == 422
    assert r.json() == BAD_REQUEST
    assert len(topups) == 0


@pytest.mark.parametrize("missing", ["reference", "phone", "amount", "callback_url"])
def test_missing_field_returns_422_and_stores_nothing(client, missing):
    data = body()
    del data[missing]
    r = client.post("/v1/topup", json=data)
    assert r.status_code == 422
    assert r.json() == BAD_REQUEST
    assert len(topups) == 0


def test_malformed_json_returns_422_and_stores_nothing(client):
    r = client.post("/v1/topup", content="{not json", headers={"Content-Type": "application/json"})
    assert r.status_code == 422
    assert r.json() == BAD_REQUEST
    assert len(topups) == 0


# ---------- failure modes ----------

def test_error_mode_topup_returns_500_and_stores_nothing(client, calls):
    topup(client, reference="OLD")
    admin(client, "mode", {"mode": "error"})
    r = topup(client, reference="R1")
    assert r.status_code == 500
    assert r.json() == {"error_code": "T500", "message": "internal error"}
    assert "R1" not in topups
    assert status(client, "OLD").status_code == 200  # status query still works
    flush(client)
    assert [p["reference"] for _, p in calls] == ["OLD"]


def test_down_mode_all_v1_routes_return_503(client):
    admin(client, "mode", {"mode": "down"})
    assert topup(client).status_code == 503
    assert status(client).status_code == 503
    # admin stays reachable so the mode can be changed back
    admin(client, "mode", {"mode": "normal"})
    assert topup(client).status_code == 202


# ---------- reset ----------

def test_reset_clears_everything_and_restores_defaults(client, calls):
    topup(client)
    admin(client, "mode", {"mode": "error"})
    admin(client, "outcome", {"outcome": "failed"})
    admin(client, "duplicate", {"enabled": True})

    admin(client, "reset")

    assert len(topups) == 0
    assert len(pending) == 0
    flush(client)
    assert calls == []  # the queued callback was cleared

    r = topup(client)  # mode is back to normal
    assert r.status_code == 202
    flush(client)
    assert status(client).json()["status"] == "SUCCESS"  # outcome back to success
    assert calls == [(URL, {"reference": "R1", "status": "success"})]  # duplicate off