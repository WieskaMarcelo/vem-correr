"""identity: convites para organizações, com RLS (RF-08, ADR-0006).

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-18

O convidado ainda não tem vínculo, então não tem contexto de organização. Para ele
achar o próprio convite pelo link, uma política extra libera a leitura quando o
e-mail do convite é o e-mail da pessoa logada (app.user_email). Assim, o banco
também garante que só a conta convidada enxerga o convite.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "invitations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("invited_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("accepted_by", sa.Uuid(), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("role IN ('owner', 'coach', 'athlete')", name="ck_invitations_role"),
        sa.CheckConstraint(
            "status IN ('pending', 'accepted', 'cancelled')", name="ck_invitations_status"
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["identity.organizations.id"],
            name="fk_invitations_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_invitations"),
        sa.UniqueConstraint("token_hash", name="uq_invitations_token_hash"),
        schema="identity",
    )
    op.create_index(
        "ix_invitations_organization_id_status",
        "invitations",
        ["organization_id", "status"],
        schema="identity",
    )
    op.create_index(
        "uq_invitations_pending_email",
        "invitations",
        ["organization_id", "email"],
        unique=True,
        schema="identity",
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.execute(
        """
        CREATE FUNCTION identity.tenant_user_email() RETURNS text
        LANGUAGE sql STABLE
        AS $$ SELECT NULLIF(current_setting('app.user_email', true), '') $$;

        ALTER TABLE identity.invitations ENABLE ROW LEVEL SECURITY;
        CREATE POLICY invitations_tenant ON identity.invitations
            USING (organization_id = identity.tenant_organization_id())
            WITH CHECK (organization_id = identity.tenant_organization_id());
        CREATE POLICY invitations_invitee ON identity.invitations FOR SELECT
            USING (email = identity.tenant_user_email());

        GRANT SELECT, INSERT, UPDATE, DELETE ON identity.invitations TO vem_correr_app;
        """
    )


def downgrade() -> None:
    op.execute("REVOKE ALL ON identity.invitations FROM vem_correr_app")
    op.drop_index("uq_invitations_pending_email", "invitations", schema="identity")
    op.drop_index("ix_invitations_organization_id_status", "invitations", schema="identity")
    op.drop_table("invitations", schema="identity")
    op.execute("DROP FUNCTION identity.tenant_user_email()")
