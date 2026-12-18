"""Casos de uso de organização (RF-06; CA-07)."""

from dataclasses import dataclass
from uuid import UUID

from vem_correr.modules.identity.application.ports import (
    AuditLog,
    Clock,
    OrganizationRepository,
)
from vem_correr.modules.identity.domain.audit import AuditAction, AuditEvent
from vem_correr.modules.identity.domain.organization import Organization, Role


@dataclass(frozen=True, slots=True)
class OrganizationMembership:
    organization: Organization
    role: Role


class CreateOrganization:
    """O usuário autenticado cria uma organização e passa a ser o único Owner.

    A auditoria vai na mesma transação da criação: ou as duas ficam, ou nenhuma.
    """

    def __init__(
        self, *, organizations: OrganizationRepository, clock: Clock, audit: AuditLog
    ) -> None:
        self._organizations = organizations
        self._clock = clock
        self._audit = audit

    def execute(
        self, *, actor_id: UUID, name: str, ip: str | None = None
    ) -> OrganizationMembership:
        now = self._clock.now()
        organization, owner = Organization.found(name=name, founder_id=actor_id, now=now)
        self._organizations.add(organization, owner)
        self._audit.record(
            AuditEvent(
                AuditAction.ORGANIZATION_CREATED,
                occurred_at=now,
                user_id=actor_id,
                organization_id=organization.id,
                ip=ip,
            )
        )
        return OrganizationMembership(organization, owner.role)


class ListMyOrganizations:
    def __init__(self, *, organizations: OrganizationRepository) -> None:
        self._organizations = organizations

    def execute(self, user_id: UUID) -> list[OrganizationMembership]:
        return [
            OrganizationMembership(org, membership.role)
            for org, membership in self._organizations.list_for_user(user_id)
        ]
