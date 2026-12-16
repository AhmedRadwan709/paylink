from datetime import UTC, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts.models import Customer, EntryType, LedgerEntry, Wallet
from app.main import app

MOBILE = "01012345678"
MISSING_WALLET_ID = 2_147_483_647  # highest possible id, never reached in a test run


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _register(client: TestClient, mobile_number: str = MOBILE) -> dict:
    response = client.post(
        "/customers", json={"name": "Sara", "mobile_number": mobile_number}
    )
    assert response.status_code == 201, response.text
    return response.json()


def _top_up(
    client: TestClient,
    wallet_id: int,
    amount: object = "100.00",
    reference: str = "TOPUP-1",
):
    return client.post(
        f"/wallets/{wallet_id}/top-ups",
        json={"amount": amount, "reference": reference},
    )


def _ledger_entry_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(LedgerEntry))


def _customer_count(session: Session, mobile_number: str) -> int:
    return session.scalar(
        select(func.count())
        .select_from(Customer)
        .where(Customer.mobile_number == mobile_number)
    )


def _add_entry(
    session: Session, wallet_id: int, reference: str, created_at: datetime
) -> None:
    session.add(
        LedgerEntry(
            wallet_id=wallet_id,
            entry_type=EntryType.TOP_UP,
            amount=Decimal("10.00"),
            reference=reference,
            created_at=created_at,
        )
    )


@pytest.fixture
def transaction_calls(db_session: Session, monkeypatch) -> dict[str, int]:
    """Count how often the session is committed or rolled back."""
    calls = {"commit": 0, "rollback": 0}
    original_commit = db_session.commit
    original_rollback = db_session.rollback

    def commit() -> None:
        calls["commit"] += 1
        original_commit()

    def rollback() -> None:
        calls["rollback"] += 1
        original_rollback()

    monkeypatch.setattr(db_session, "commit", commit)
    monkeypatch.setattr(db_session, "rollback", rollback)
    return calls


# ---------------------------------------------------------------------------
# POST /customers
# ---------------------------------------------------------------------------

def test_registering_returns_201_with_a_basic_customer_and_a_wallet_id(
    client: TestClient, db_session: Session
):
    response = client.post(
        "/customers", json={"name": "Sara", "mobile_number": MOBILE}
    )

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {
        "customer_id",
        "wallet_id",
        "name",
        "mobile_number",
        "verification_level",
    }
    assert body["name"] == "Sara"
    assert body["mobile_number"] == MOBILE
    assert body["verification_level"] == "BASIC"
    assert isinstance(body["customer_id"], int)
    assert isinstance(body["wallet_id"], int)
    wallet = db_session.get(Wallet, body["wallet_id"])
    assert wallet is not None
    assert wallet.customer_id == body["customer_id"]


def test_registering_a_duplicate_mobile_number_returns_409(
    client: TestClient, db_session: Session
):
    _register(client)

    response = client.post(
        "/customers", json={"name": "Someone Else", "mobile_number": MOBILE}
    )

    assert response.status_code == 409
    assert _customer_count(db_session, MOBILE) == 1


# ---------------------------------------------------------------------------
# POST /wallets/{wallet_id}/top-ups
# ---------------------------------------------------------------------------

def test_top_up_returns_201_with_the_new_entry_and_the_new_balance(
    client: TestClient, db_session: Session
):
    wallet_id = _register(client)["wallet_id"]

    response = _top_up(client, wallet_id, "100.00", "TOPUP-1")

    assert response.status_code == 201
    body = response.json()
    assert body["balance"] == {"available": "100.00", "held": "0.00"}
    assert body["entry"]["entry_type"] == "TOP_UP"
    assert body["entry"]["amount"] == "100.00"
    assert body["entry"]["reference"] == "TOPUP-1"
    entries = list(
        db_session.scalars(select(LedgerEntry).where(LedgerEntry.wallet_id == wallet_id))
    )
    assert len(entries) == 1
    assert entries[0].amount == Decimal("100.00")


def test_two_top_ups_add_up_in_the_balance(client: TestClient):
    wallet_id = _register(client)["wallet_id"]

    _top_up(client, wallet_id, "100.00", "TOPUP-1")
    second = _top_up(client, wallet_id, "50.25", "TOPUP-2")

    assert second.status_code == 201
    assert second.json()["balance"] == {"available": "150.25", "held": "0.00"}
    balance = client.get(f"/wallets/{wallet_id}/balance").json()
    assert balance["available"] == "150.25"
    assert balance["held"] == "0.00"


@pytest.mark.parametrize(
    "bad_amount",
    [
        pytest.param(100.5, id="json-number-with-decimals"),  # invalid on purpose
        pytest.param(100, id="json-integer"),  # invalid on purpose
        pytest.param("0.00", id="zero"),
        pytest.param("-10.00", id="negative"),
        pytest.param("10.005", id="three-decimals"),
    ],
)
def test_top_up_with_an_invalid_amount_returns_422_and_writes_nothing(
    client: TestClient, db_session: Session, bad_amount: object
):
    wallet_id = _register(client)["wallet_id"]
    entries_before = _ledger_entry_count(db_session)

    response = _top_up(client, wallet_id, bad_amount)

    assert response.status_code == 422
    assert _ledger_entry_count(db_session) == entries_before


def test_top_up_for_an_unknown_wallet_returns_404_and_writes_nothing(
    client: TestClient, db_session: Session
):
    entries_before = _ledger_entry_count(db_session)

    response = _top_up(client, MISSING_WALLET_ID)

    assert response.status_code == 404
    assert _ledger_entry_count(db_session) == entries_before


# ---------------------------------------------------------------------------
# GET /wallets/{wallet_id}/balance
# ---------------------------------------------------------------------------

def test_balance_of_a_new_wallet_is_zero_available_and_zero_held(client: TestClient):
    wallet_id = _register(client)["wallet_id"]

    response = client.get(f"/wallets/{wallet_id}/balance")

    assert response.status_code == 200
    body = response.json()
    assert body["available"] == "0.00"
    assert body["held"] == "0.00"


def test_balance_of_an_unknown_wallet_returns_404(client: TestClient):
    response = client.get(f"/wallets/{MISSING_WALLET_ID}/balance")

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# GET /wallets/{wallet_id}/transactions
# ---------------------------------------------------------------------------

def test_transactions_are_returned_newest_first(
    client: TestClient, db_session: Session
):
    wallet_id = _register(client)["wallet_id"]
    # The newer entry is inserted first (lower id), so ordering by id would be wrong.
    _add_entry(db_session, wallet_id, "NEWER", datetime(2026, 12, 2, 10, 0, tzinfo=UTC))
    _add_entry(db_session, wallet_id, "OLDER", datetime(2026, 12, 1, 10, 0, tzinfo=UTC))
    db_session.commit()

    response = client.get(f"/wallets/{wallet_id}/transactions")

    assert response.status_code == 200
    assert [entry["reference"] for entry in response.json()] == ["NEWER", "OLDER"]


def test_each_transaction_has_the_expected_fields(client: TestClient):
    wallet_id = _register(client)["wallet_id"]
    _top_up(client, wallet_id, "100.00", "TOPUP-1")

    response = client.get(f"/wallets/{wallet_id}/transactions")

    assert response.status_code == 200
    entries = response.json()
    assert len(entries) == 1
    entry = entries[0]
    assert set(entry) == {
        "entry_type",
        "amount",
        "reference",
        "payment_reference",
        "created_at",
    }
    assert entry["entry_type"] == "TOP_UP"
    assert entry["amount"] == "100.00"
    assert entry["reference"] == "TOPUP-1"
    assert entry["payment_reference"] is None
    assert datetime.fromisoformat(entry["created_at"]).tzinfo is not None


def test_transactions_of_a_new_wallet_are_an_empty_list(client: TestClient):
    wallet_id = _register(client)["wallet_id"]

    response = client.get(f"/wallets/{wallet_id}/transactions")

    assert response.status_code == 200
    assert response.json() == []


def test_transactions_of_an_unknown_wallet_return_404(client: TestClient):
    response = client.get(f"/wallets/{MISSING_WALLET_ID}/transactions")

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Commit and rollback in the routes
# ---------------------------------------------------------------------------

def test_successful_writes_commit_exactly_once(
    client: TestClient, transaction_calls: dict[str, int]
):
    registered = client.post(
        "/customers", json={"name": "Sara", "mobile_number": MOBILE}
    )
    assert registered.status_code == 201
    assert transaction_calls["commit"] == 1

    transaction_calls["commit"] = 0
    topped_up = _top_up(client, registered.json()["wallet_id"])
    assert topped_up.status_code == 201
    assert transaction_calls["commit"] == 1


def test_failed_writes_roll_back_and_do_not_commit(
    client: TestClient, transaction_calls: dict[str, int]
):
    _register(client)

    transaction_calls.update(commit=0, rollback=0)
    duplicate = client.post(
        "/customers", json={"name": "Someone Else", "mobile_number": MOBILE}
    )
    assert duplicate.status_code == 409
    assert transaction_calls["commit"] == 0
    assert transaction_calls["rollback"] >= 1

    transaction_calls.update(commit=0, rollback=0)
    unknown_wallet = _top_up(client, MISSING_WALLET_ID)
    assert unknown_wallet.status_code == 404
    assert transaction_calls["commit"] == 0
    assert transaction_calls["rollback"] >= 1


# ---------------------------------------------------------------------------
# OpenAPI: the public surface (these tests need no database)
# ---------------------------------------------------------------------------

def test_openapi_lists_the_four_public_wallet_routes():
    paths = app.openapi()["paths"]

    assert "post" in paths["/customers"]
    assert "post" in paths["/wallets/{wallet_id}/top-ups"]
    assert "get" in paths["/wallets/{wallet_id}/balance"]
    assert "get" in paths["/wallets/{wallet_id}/transactions"]


def test_openapi_has_no_hold_charge_or_release_path():
    paths = app.openapi()["paths"]

    money_moving = [
        path
        for path in paths
        if any(word in path for word in ("hold", "charge", "release"))
    ]
    assert money_moving == []