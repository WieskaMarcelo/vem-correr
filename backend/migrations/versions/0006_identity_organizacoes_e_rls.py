"""identity: organizações, vínculos, RLS e papel da aplicação (RF-06, RNF-04, ADR-0006).

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "vem_correr_app"

# Tabelas de conta: fora do tenant, sem RLS. A aplicação lê e escreve.
ACCOUNT_TABLES = ("users", "consents", "sessions", "login_failures", "rate_limit_hits")
# Dados de tenant: RLS obrigatória (ADR-0002).
TENANT_TABLES = ("organizations", "memberships")


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_organizations"),
        schema="identity",
    )
    op.create_table(
        "memberships",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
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
        sa.PrimaryKeyConstraint("organization_id", "user_id", name="pk_memberships"),
        sa.CheckConstraint("role IN ('owner', 'coach', 'athlete')", name="ck_memberships_role"),
        schema="identity",
    )
    op.create_index("ix_memberships_user_id", "memberships", ["user_id"], schema="identity")

    # Contexto da requisição, definido por transação com set_config(..., true).
    # Sem contexto, as funções devolvem NULL e nenhuma linha passa nas políticas (CA-14).
    op.execute(
        """
        CREATE FUNCTION identity.current_organization_id() RETURNS uuid
        LANGUAGE sql STABLE AS
        $$ SELECT nullif(current_setting('app.organization_id', true), '')::uuid $$
        """
    )
    op.execute(
        """
        CREATE FUNCTION identity.current_user_id() RETURNS uuid
        LANGUAGE sql STABLE AS
        $$ SELECT nullif(current_setting('app.user_id', true), '')::uuid $$
        """
    )

    for table in TENANT_TABLES:
        op.execute(f"ALTER TABLE identity.{table} ENABLE ROW LEVEL SECURITY")
        # FORCE: nem o dono da tabela escapa das políticas (só superusuário).
        op.execute(f"ALTER TABLE identity.{table} FORCE ROW LEVEL SECURITY")

    # Leitura e escrita só na organização ativa.
    op.execute(
        """
        CREATE POLICY tenant_isolation ON identity.organizations
        USING (id = identity.current_organization_id())
        WITH CHECK (id = identity.current_organization_id())
        """
    )
    op.execute(
        """
        CREATE POLICY tenant_isolation ON identity.memberships
        USING (organization_id = identity.current_organization_id())
        WITH CHECK (organization_id = identity.current_organization_id())
        """
    )
    # Exceção só de leitura: a pessoa vê os próprios vínculos e as organizações em que
    # tem vínculo, para escolher a organização ativa (RF-07).
    op.execute(
        """
        CREATE POLICY own_memberships ON identity.memberships FOR SELECT
        USING (user_id = identity.current_user_id())
        """
    )
    op.execute(
        """
        CREATE POLICY member_organizations ON identity.organizations FOR SELECT
        USING (EXISTS (
            SELECT 1 FROM identity.memberships m
            WHERE m.organization_id = organizations.id
              AND m.user_id = identity.current_user_id()
        ))
        """
    )

    # Papel sem privilégios com que a aplicação opera (ADR-0006). Papéis valem para o
    # cluster inteiro, por isso a criação é condicional.
    op.execute(
        f"""
        DO $$ BEGIN
          IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{APP_ROLE}') THEN
            CREATE ROLE {APP_ROLE} NOLOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
          END IF;
        END $$
        """
    )
    op.execute(f"GRANT {APP_ROLE} TO CURRENT_USER")
    op.execute(f"GRANT USAGE ON SCHEMA identity TO {APP_ROLE}")
    tables = ", ".join(f"identity.{t}" for t in (*ACCOUNT_TABLES, *TENANT_TABLES))
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {tables} TO {APP_ROLE}")
    # Auditoria só de inclusão (RF-15): a aplicação não lê, altera nem apaga eventos.
    op.execute(f"GRANT INSERT ON identity.audit_events TO {APP_ROLE}")
    op.execute(f"GRANT USAGE ON ALL SEQUENCES IN SCHEMA identity TO {APP_ROLE}")


def downgrade() -> None:
    # O papel não é apagado: outros bancos do mesmo cluster podem usá-lo.
    op.execute(f"REVOKE ALL ON ALL SEQUENCES IN SCHEMA identity FROM {APP_ROLE}")
    tables = ", ".join(f"identity.{t}" for t in (*ACCOUNT_TABLES, "audit_events"))
    op.execute(f"REVOKE ALL ON {tables} FROM {APP_ROLE}")
    op.execute(f"REVOKE USAGE ON SCHEMA identity FROM {APP_ROLE}")
    # Esta política de organizations consulta memberships: sai antes das tabelas.
    op.execute("DROP POLICY member_organizations ON identity.organizations")
    op.drop_index("ix_memberships_user_id", "memberships", schema="identity")
    op.drop_table("memberships", schema="identity")
    op.drop_table("organizations", schema="identity")
    op.execute("DROP FUNCTION identity.current_user_id()")
    op.execute("DROP FUNCTION identity.current_organization_id()")
