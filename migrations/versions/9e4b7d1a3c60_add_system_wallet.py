"""add system wallet

Revision ID: 9e4b7d1a3c60
Revises: 7c1e4a9d2f58
Create Date: 2026-12-14 01:15:00.000000

"""
from collections.abc import Sequence

from alembic import op

revision: str = "9e4b7d1a3c60"
down_revision: str | None = "7c1e4a9d2f58"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NO_SYSTEM_WALLET = (
    "NOT EXISTS (SELECT 1 FROM wallets WHERE customer_id IS NULL AND agent_id IS NULL)"
)


def upgrade() -> None:
    # The system wallet is the wallet with no customer and no agent.
    # Inserted only if it is missing, so running this twice is safe.
    op.execute(
        "INSERT INTO wallets (customer_id, agent_id) "
        f"SELECT NULL, NULL WHERE {NO_SYSTEM_WALLET}"
    )


def downgrade() -> None:
    op.execute("DELETE FROM wallets WHERE customer_id IS NULL AND agent_id IS NULL")