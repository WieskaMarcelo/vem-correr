"""Organizações e vínculos em PostgreSQL, com RLS (RF-06, RF-07, ADR-0006).

As consultas filtram por usuário na aplicação, e o banco filtra de novo pelas
políticas RLS: são as duas camadas do RNF-04. Se uma falhar, a outra segura.
"""

from uuid import UUID

from sqlalchemy import Connection, Row, insert, select

from vem_correr.modules.identity.domain.organization import (
    Membership,
    MyOrganization,
    Organization,
    OrganizationName,
    OrganizationStatus,
    Role,
)
from vem_correr.modules.identity.infrastructure.tables import memberships, organizations
from vem_correr.modules.identity.infrastructure.tenant_context import set_tenant_organization

_MINE = select(organizations, memberships.c.role).join(
    memberships, memberships.c.organization_id == organizations.c.id
)


def _to_mine(row: Row[tuple[object, ...]]) -> MyOrganization:
    return MyOrganization(
        organization=Organization(
            id=row.id,
            name=OrganizationName(row.name),
            status=OrganizationStatus(row.status),
            created_at=row.created_at,
        ),
        role=Role(row.role),
    )


class SqlAlchemyOrganizationRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def add(self, organization: Organization, owner: Membership) -> None:
        # Criar a organização é entrar no contexto dela: sem isso, a política de
        # inclusão (WITH CHECK) recusaria as duas linhas.
        set_tenant_organization(self._conn, organization.id)
        self._conn.execute(
            insert(organizations).values(
                id=organization.id,
                name=organization.name.value,
                status=organization.status.value,
                created_at=organization.created_at,
            )
        )
        self.add_member(owner)

    def add_member(self, membership: Membership) -> None:
        """Exige o contexto da organização já definido (TenantScope.enter)."""
        self._conn.execute(
            insert(memberships).values(
                id=membership.id,
                organization_id=membership.organization_id,
                user_id=membership.user_id,
                role=membership.role.value,
                created_at=membership.created_at,
            )
        )

    def list_for_user(self, user_id: UUID) -> list[MyOrganization]:
        rows = self._conn.execute(_MINE.where(memberships.c.user_id == user_id)).all()
        return [_to_mine(row) for row in rows]

    def get_for_member(self, organization_id: UUID, user_id: UUID) -> MyOrganization | None:
        row = self._conn.execute(
            _MINE.where(memberships.c.user_id == user_id).where(
                organizations.c.id == organization_id
            )
        ).one_or_none()
        return _to_mine(row) if row else None
