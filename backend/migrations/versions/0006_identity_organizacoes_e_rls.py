"""identity: organizações, vínculos, RLS e papel de banco da aplicação (RF-06, ADR-0006).

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-18

Cria o papel `vem_correr_app` (sem login, sem BYPASSRLS, dono de nada), que a API
assume ao conectar. Papéis valem para o servidor inteiro, não para um banco: por
isso o downgrade só retira os privilégios e não apaga o papel, que pode estar em
uso por outro banco do mesmo servidor.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_organizations"),
        schema="identity",
    )
    op.create_table(
        "memberships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("role IN ('owner', 'coach', 'athlete')", name="ck_memberships_role"),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["identity.organizations.id"],
            name="fk_memberships_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["identity.users.id"],
            name="fk_memberships_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_memberships"),
        sa.UniqueConstraint("organization_id", "user_id", name="uq_memberships_organization_id"),
        schema="identity",
    )
    op.create_index("ix_memberships_user_id", "memberships", ["user_id"], schema="identity")
    op.add_column(
        "sessions",
        sa.Column("active_organization_id", sa.Uuid(), nullable=True),
        schema="identity",
    )
    op.create_foreign_key(
        "fk_sessions_active_organization_id_organizations",
        "sessions",
        "organizations",
        ["active_organization_id"],
        ["id"],
        source_schema="identity",
        referent_schema="identity",
        ondelete="SET NULL",
    )

    # Contexto do tenant (ADR-0006). current_setting(..., true) devolve nulo ou ''
    # quando nada foi definido; NULLIF transforma '' em nulo, e comparar com nulo
    # nunca é verdadeiro: sem contexto, nenhuma linha volta (CA-14).
    op.execute(
        """
        CREATE FUNCTION identity.tenant_organization_id() RETURNS uuid
        LANGUAGE sql STABLE
        AS $$ SELECT NULLIF(current_setting('app.organization_id', true), '')::uuid $$;

        CREATE FUNCTION identity.tenant_user_id() RETURNS uuid
        LANGUAGE sql STABLE
        AS $$ SELECT NULLIF(current_setting('app.user_id', true), '')::uuid $$;

        ALTER TABLE identity.organizations ENABLE ROW LEVEL SECURITY;
        ALTER TABLE identity.memberships ENABLE ROW LEVEL SECURITY;

        -- Dentro da organização ativa: ler e gravar.
        CREATE POLICY organizations_tenant ON identity.organizations
            USING (id = identity.tenant_organization_id())
            WITH CHECK (id = identity.tenant_organization_id());
        CREATE POLICY memberships_tenant ON identity.memberships
            USING (organization_id = identity.tenant_organization_id())
            WITH CHECK (organization_id = identity.tenant_organization_id());

        -- Fora dela: a pessoa só lê os próprios vínculos e as organizações em que
        -- tem vínculo, para listar e trocar de organização (RF-07).
        CREATE POLICY memberships_own ON identity.memberships FOR SELECT
            USING (user_id = identity.tenant_user_id());
        CREATE POLICY organizations_member ON identity.organizations FOR SELECT
            USING (id IN (
                SELECT m.organization_id FROM identity.memberships m
                WHERE m.user_id = identity.tenant_user_id()
            ));
        """
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'vem_correr_app') THEN
                CREATE ROLE vem_correr_app NOLOGIN NOSUPERUSER NOBYPASSRLS;
            END IF;
        END
        $$;
        GRANT USAGE ON SCHEMA identity TO vem_correr_app;
        GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA identity TO vem_correr_app;
        GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA identity TO vem_correr_app;
        -- RF-15: a auditoria é só de inclusão, também para o banco.
        REVOKE UPDATE, DELETE ON identity.audit_events FROM vem_correr_app;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        REVOKE ALL ON ALL SEQUENCES IN SCHEMA identity FROM vem_correr_app;
        REVOKE ALL ON ALL TABLES IN SCHEMA identity FROM vem_correr_app;
        REVOKE USAGE ON SCHEMA identity FROM vem_correr_app;
        """
    )
    op.drop_constraint(
        "fk_sessions_active_organization_id_organizations",
        "sessions",
        schema="identity",
        type_="foreignkey",
    )
    op.drop_column("sessions", "active_organization_id", schema="identity")
    # A política de organizations consulta memberships: sai antes das tabelas.
    op.execute("DROP POLICY organizations_member ON identity.organizations")
    op.drop_index("ix_memberships_user_id", "memberships", schema="identity")
    op.drop_table("memberships", schema="identity")
    op.drop_table("organizations", schema="identity")
    op.execute(
        "DROP FUNCTION identity.tenant_user_id(); DROP FUNCTION identity.tenant_organization_id();"
    )
