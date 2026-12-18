"""Organizações e vínculos em PostgreSQL, com RLS (RF-06, RF-07, ADR-0006).

As consultas filtram por usuário na aplicação, e o banco filtra de novo pelas
políticas RLS: são as duas camadas do RNF-04. Se uma falhar, a outra segura.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import Connection, Row, delete, func, insert, select, update

from vem_correr.modules.identity.domain.organization import (
    Member,
    Membership,
    MyOrganization,
    Organization,
    OrganizationName,
    OrganizationStatus,
    Role,
)
from vem_correr.modules.identity.domain.value_objects import EmailAddress, PersonName
from vem_correr.modules.identity.infrastructure.tables import memberships, organizations, users
from vem_correr.modules.identity.infrastructure.tenant_context import set_tenant_organization

_MINE = select(organizations, memberships.c.role).join(
    memberships, memberships.c.organization_id == organizations.c.id
)


# Usuários ficam fora do tenant (sem RLS); o filtro por organização vem dos vínculos,
# que têm RLS. Só o nome e o e-mail saem da tabela de usuários.
_MEMBERS = select(
    memberships.c.id.label("membership_id"),
    memberships.c.user_id,
    memberships.c.role,
    memberships.c.created_at,
    users.c.name,
    users.c.email,
).join(users, users.c.id == memberships.c.user_id)


def _to_member(row: Any) -> Member:
    return Member(
        membership_id=row.membership_id,
        user_id=row.user_id,
        name=PersonName(row.name),
        email=EmailAddress(row.email),
        role=Role(row.role),
        since=row.created_at,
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

    def list_members(self, organization_id: UUID, roles: frozenset[Role]) -> list[Member]:
        rows = self._conn.execute(
            _MEMBERS.where(memberships.c.organization_id == organization_id)
            .where(memberships.c.role.in_([r.value for r in roles]))
            .order_by(users.c.name)
        ).all()
        return [_to_member(row) for row in rows]

    def get_member(self, organization_id: UUID, membership_id: UUID) -> Member | None:
        row = self._conn.execute(
            _MEMBERS.where(memberships.c.organization_id == organization_id).where(
                memberships.c.id == membership_id
            )
        ).one_or_none()
        return _to_member(row) if row else None

    def count_owners(self, organization_id: UUID) -> int:
        return int(
            self._conn.execute(
                select(func.count())
                .select_from(memberships)
                .where(memberships.c.organization_id == organization_id)
                .where(memberships.c.role == Role.OWNER.value)
            ).scalar_one()
        )

    def change_role(self, membership_id: UUID, role: Role) -> None:
        self._conn.execute(
            update(memberships).where(memberships.c.id == membership_id).values(role=role.value)
        )

    def remove_member(self, membership_id: UUID) -> None:
        self._conn.execute(delete(memberships).where(memberships.c.id == membership_id))
