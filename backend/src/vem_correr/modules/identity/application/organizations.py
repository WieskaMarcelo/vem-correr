"""Casos de uso de organizações: criar, listar e trocar a ativa (RF-06, RF-07, RF-11)."""

from dataclasses import dataclass
from uuid import UUID

from vem_correr.modules.identity.application.ports import (
    AuditLog,
    Clock,
    OrganizationRepository,
    SessionRepository,
)
from vem_correr.modules.identity.domain.audit import AuditAction, AuditEvent
from vem_correr.modules.identity.domain.errors import OrganizationNotFoundError
from vem_correr.modules.identity.domain.organization import (
    MyOrganization,
    Organization,
    OrganizationName,
)
from vem_correr.modules.identity.domain.session import Session


class CreateOrganization:
    """Cria a organização, faz de quem criou o único Owner e a torna ativa (CA-07)."""

    def __init__(
        self,
        *,
        organizations: OrganizationRepository,
        sessions: SessionRepository,
        clock: Clock,
        audit: AuditLog,
    ) -> None:
        self._organizations = organizations
        self._sessions = sessions
        self._clock = clock
        self._audit = audit

    def execute(
        self, *, user_id: UUID, session: Session, name: str, ip: str | None = None
    ) -> MyOrganization:
        now = self._clock.now()
        organization, owner = Organization.found(
            name=OrganizationName.parse(name), founder_id=user_id, now=now
        )
        self._organizations.add(organization, owner)
        session.active_organization_id = organization.id
        self._sessions.save(session)
        self._audit.record(
            AuditEvent(
                AuditAction.ORGANIZATION_CREATED,
                occurred_at=now,
                user_id=user_id,
                organization_id=organization.id,
                ip=ip,
            )
        )
        return MyOrganization(organization=organization, role=owner.role)


@dataclass(frozen=True, slots=True)
class MyOrganizations:
    organizations: list[MyOrganization]
    active_organization_id: UUID | None


class ListMyOrganizations:
    def __init__(self, *, organizations: OrganizationRepository) -> None:
        self._organizations = organizations

    def execute(self, *, user_id: UUID, session: Session) -> MyOrganizations:
        mine = sorted(
            self._organizations.list_for_user(user_id),
            key=lambda o: o.organization.name.value.casefold(),
        )
        ids = {o.organization.id for o in mine}
        # Vínculo removido (RF-09) faz a organização ativa deixar de valer na hora.
        active = session.active_organization_id
        return MyOrganizations(
            organizations=mine, active_organization_id=active if active in ids else None
        )


class SwitchActiveOrganization:
    """Troca a organização ativa sem novo login (RF-07, CA-12)."""

    def __init__(
        self, *, organizations: OrganizationRepository, sessions: SessionRepository
    ) -> None:
        self._organizations = organizations
        self._sessions = sessions

    def execute(self, *, user_id: UUID, session: Session, organization_id: UUID) -> MyOrganization:
        mine = self._organizations.get_for_member(organization_id, user_id)
        if mine is None:
            # RF-11: "não encontrado" também para a de outra pessoa, sem confirmar que existe.
            raise OrganizationNotFoundError()
        session.active_organization_id = organization_id
        self._sessions.save(session)
        return mine
