"""identity: leitura do log de auditoria pelo Owner, com RLS (RF-15, RF-10, ADR-0006).

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-24

A auditoria é gravada também fora de uma organização (login, recuperação de senha),
então a inclusão continua livre para a API. A leitura só devolve eventos da
organização do contexto (app.organization_id): sem contexto, nenhuma linha volta, e
eventos sem organização nunca são lidos pela API. UPDATE e DELETE seguem revogados
desde a 0006, então não precisam de política.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_audit_events_organization_id_occurred_at",
        "audit_events",
        ["organization_id", "occurred_at"],
        schema="identity",
    )
    op.execute(
        """
        ALTER TABLE identity.audit_events ENABLE ROW LEVEL SECURITY;
        CREATE POLICY audit_events_insert ON identity.audit_events FOR INSERT
            WITH CHECK (true);
        CREATE POLICY audit_events_tenant ON identity.audit_events FOR SELECT
            USING (organization_id = identity.tenant_organization_id());
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP POLICY audit_events_tenant ON identity.audit_events;
        DROP POLICY audit_events_insert ON identity.audit_events;
        ALTER TABLE identity.audit_events DISABLE ROW LEVEL SECURITY;
        """
    )
    op.drop_index("ix_audit_events_organization_id_occurred_at", "audit_events", schema="identity")
