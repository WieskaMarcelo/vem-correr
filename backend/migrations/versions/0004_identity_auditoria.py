"""identity: eventos de auditoria (RF-15).

Sem chave estrangeira para users: ver o comentário em infrastructure/tables.py.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("organization_id", sa.Uuid(), nullable=True),
        sa.Column("ip", sa.String(length=45), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_audit_events"),
        schema="identity",
    )
    op.create_index(
        "ix_audit_events_user_id_occurred_at",
        "audit_events",
        ["user_id", "occurred_at"],
        schema="identity",
    )
    op.create_index(
        "ix_audit_events_occurred_at", "audit_events", ["occurred_at"], schema="identity"
    )


def downgrade() -> None:
    op.drop_index("ix_audit_events_occurred_at", "audit_events", schema="identity")
    op.drop_index("ix_audit_events_user_id_occurred_at", "audit_events", schema="identity")
    op.drop_table("audit_events", schema="identity")
