import os
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from app.accounts.models import Agent, Customer, Hold, LedgerEntry, Wallet

REPO_ROOT = Path(__file__).resolve().parent.parent

# A value that never connects. Creating the engine does not open a connection.
PLACEHOLDER_DATABASE_URL = (
    "postgresql+psycopg2://placeholder:placeholder@localhost:5432/placeholder_test"
)


def _ensure_database_url() -> None:
    """Make 'import app.main' work when DATABASE_URL is not set (local runs).

    app.db.session reads DATABASE_URL the first time it is imported. CI sets it.
    Locally we fall back to TEST_DATABASE_URL, or to a placeholder. Tests never
    use this engine: the client fixture replaces get_db with db_session, and
    _upgrade_to_head overrides the URL for Alembic.
    """
    if not os.environ.get("DATABASE_URL"):
        os.environ["DATABASE_URL"] = (
            os.environ.get("TEST_DATABASE_URL") or PLACEHOLDER_DATABASE_URL
        )


_ensure_database_url()


def _get_test_database_url() -> str:
    """Return TEST_DATABASE_URL; skip locally if missing, fail in CI; refuse unsafe names."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        if os.environ.get("CI"):
            pytest.fail(
                "TEST_DATABASE_URL must be set in CI: database tests may not be skipped there.",
                pytrace=False,
            )
        pytest.skip("TEST_DATABASE_URL is not set, so database tests are skipped.")
    database_name = make_url(url).database
    if database_name is None or not database_name.endswith("_test"):
        pytest.fail(
            "Refusing to run database tests: the database name in "
            f"TEST_DATABASE_URL must end with '_test' (got {database_name!r}).",
            pytrace=False,
        )
    return url


def _upgrade_to_head(url: str) -> None:
    """Run 'alembic upgrade head' against the given database URL.

    migrations/env.py reads app.db.session.settings.database_url, which is built
    from DATABASE_URL the first time app.db.session is imported. So we set
    DATABASE_URL to the test URL while Alembic runs, and also override
    settings.database_url in case the module was already imported.
    """
    # No alembic.ini file: avoids env.py calling fileConfig(), which would
    # reconfigure logging in the middle of the test run.
    config = Config()
    config.set_main_option("script_location", (REPO_ROOT / "migrations").as_posix())

    with patch.dict(os.environ, {"DATABASE_URL": url}):
        from app.db.session import settings

        with patch.object(settings, "database_url", url):
            command.upgrade(config, "head")


@pytest.fixture(scope="session")
def db_engine() -> Iterator[Engine]:
    """Engine for the test database, with the schema built once by Alembic."""
    url = _get_test_database_url()
    _upgrade_to_head(url)
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine: Engine) -> Iterator[Session]:
    """A Session whose work is always rolled back when the test ends."""
    connection = db_engine.connect()
    outer_transaction = connection.begin()
    # commit() and rollback() on this session only touch SAVEPOINTs inside the
    # outer transaction, which is never committed.
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


def _delete_test_data(engine: Engine) -> None:
    """Delete every row tests create, but keep the seeded system wallet."""
    with engine.begin() as connection:
        # A stuck worker thread must make this fail, not hang.
        connection.execute(text("SET LOCAL lock_timeout = '5s'"))
        connection.execute(delete(LedgerEntry))
        connection.execute(delete(Hold))
        connection.execute(
            delete(Wallet).where(
                Wallet.customer_id.is_not(None) | Wallet.agent_id.is_not(None)
            )
        )
        connection.execute(delete(Customer))
        connection.execute(delete(Agent))


@pytest.fixture
def committed_session_factory(db_engine: Engine) -> Iterator[sessionmaker[Session]]:
    """Sessions that really commit, for tests with several threads.

    Rows are cleaned up before the test (leftovers of an interrupted run) and
    after it. Each thread must create its own Session from this factory.
    """
    _delete_test_data(db_engine)
    yield sessionmaker(bind=db_engine)
    _delete_test_data(db_engine)


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    """TestClient whose get_db dependency yields the rolled-back test session."""
    # Imported here, after _ensure_database_url() has run.
    from app.db.session import get_db
    from app.main import app

    def override_get_db() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)