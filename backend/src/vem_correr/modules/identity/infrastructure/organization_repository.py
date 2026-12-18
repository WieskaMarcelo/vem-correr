"""Organizações e vínculos em PostgreSQL com RLS (RF-06, RNF-04)."""

from uuid import UUID

from sqlalchemy import Connection, func, insert, select

from vem_correr.modules.identity.domain.organization import (
    Membership,
    Organization,
    OrganizationName,
    Role,
)
from vem_correr.modules.identity.infrastructure.tables import memberships, organizations
from vem_correr.modules.identity.infrastructure.tenant_context import (
    set_active_organization,
    set_current_user,
)


class SqlAlchemyOrganizationRepository:
    def __init__(self, connection: Connection) -> None:
        self._conn = connection

    def add(self, organization: Organization, owner: Membership) -> None:
        # A organização nasce aqui: o tenant ativo da transação passa a ser ela, e as
        # políticas RLS só aceitam linhas com este organization_id.
        set_active_organization(self._conn, organization.id)
        self._conn.execute(
            insert(organizations).values(
                id=organization.id,
                name=organization.name.value,
                created_at=organization.created_at,
            )
        )
        self._conn.execute(
            insert(memberships).values(
                organization_id=owner.organization_id,
                user_id=owner.user_id,
                role=owner.role.value,
                created_at=owner.created_at,
            )
        )

    def list_for_user(self, user_id: UUID) -> list[tuple[Organization, Membership]]:
        set_current_user(self._conn, user_id)
        rows = self._conn.execute(
            select(
                organizations.c.id,
                organizations.c.name,
                organizations.c.created_at,
                memberships.c.role,
                memberships.c.created_at.label("joined_at"),
            )
            .join(memberships, memberships.c.organization_id == organizations.c.id)
            .where(memberships.c.user_id == user_id)
            .order_by(func.lower(organizations.c.name), organizations.c.id)
        ).all()
        return [
            (
                Organization(id=row.id, name=OrganizationName(row.name), created_at=row.created_at),
                Membership(
                    organization_id=row.id,
                    user_id=user_id,
                    role=Role(row.role),
                    created_at=row.joined_at,
                ),
            )
            for row in rows
        ]
