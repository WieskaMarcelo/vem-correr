"""identity: link de recuperação de senha (RF-03, RNF-02).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("password_reset_token_hash", sa.String(length=128), nullable=True),
        schema="identity",
    )
    op.add_column(
        "users",
        sa.Column("password_reset_expires_at", sa.DateTime(timezone=True), nullable=True),
        schema="identity",
    )
    op.create_unique_constraint(
        "uq_users_password_reset_token_hash",
        "users",
        ["password_reset_token_hash"],
        schema="identity",
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_users_password_reset_token_hash", "users", schema="identity", type_="unique"
    )
    op.drop_column("users", "password_reset_expires_at", schema="identity")
    op.drop_column("users", "password_reset_token_hash", schema="identity")
