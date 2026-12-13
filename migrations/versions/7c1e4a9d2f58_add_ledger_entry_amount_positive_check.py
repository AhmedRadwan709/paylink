"""add ledger entry amount positive check

Revision ID: 7c1e4a9d2f58
Revises: a3d2b43b0151
Create Date: 2026-12-13 15:00:00.000000

"""
from collections.abc import Sequence

from alembic import op

revision: str = "7c1e4a9d2f58"
down_revision: str | None = "a3d2b43b0151"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # op.f() means "use this exact name": the naming convention is not applied again.
    op.create_check_constraint(
        op.f("ck_ledger_entries_amount_positive"),
        "ledger_entries",
        "amount > 0",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_ledger_entries_amount_positive"),
        "ledger_entries",
        type_="check",
    )