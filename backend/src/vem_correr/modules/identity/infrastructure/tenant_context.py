"""Contexto do tenant na transação do PostgreSQL (ADR-0006).

`set_config(..., true)` equivale a SET LOCAL: o valor some no fim da transação, então
nunca passa para a próxima requisição que reutilizar a conexão do pool. As políticas
RLS leem esses valores pelas funções identity.tenant_user_id() e
identity.tenant_organization_id().
"""

from uuid import UUID

from sqlalchemy import Connection, text


def set_tenant_user(conn: Connection, user_id: UUID) -> None:
    conn.execute(text("SELECT set_config('app.user_id', :v, true)"), {"v": str(user_id)})


def set_tenant_user_email(conn: Connection, email: str) -> None:
    """Usado só pela política que deixa o convidado ler o próprio convite (RF-08)."""
    conn.execute(text("SELECT set_config('app.user_email', :v, true)"), {"v": email})


def set_tenant_organization(conn: Connection, organization_id: UUID) -> None:
    conn.execute(
        text("SELECT set_config('app.organization_id', :v, true)"), {"v": str(organization_id)}
    )


class SqlTenantScope:
    """Implementa a porta TenantScope na conexão da transação atual."""

    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def enter(self, organization_id: UUID) -> None:
        set_tenant_organization(self._conn, organization_id)
