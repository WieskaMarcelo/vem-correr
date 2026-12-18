"""identity: contagem de pedidos por IP (RNF-03).

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "rate_limit_hits",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("bucket", sa.String(length=32), nullable=False),
        sa.Column("client_key", sa.String(length=45), nullable=False),
        sa.Column("hit_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_rate_limit_hits"),
        schema="identity",
    )
    op.create_index(
        "ix_rate_limit_hits_bucket_client_key_hit_at",
        "rate_limit_hits",
        ["bucket", "client_key", "hit_at"],
        schema="identity",
    )


def downgrade() -> None:
    op.drop_index(
        "ix_rate_limit_hits_bucket_client_key_hit_at", "rate_limit_hits", schema="identity"
    )
    op.drop_table("rate_limit_hits", schema="identity")
