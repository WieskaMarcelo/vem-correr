"""Membros da organização ativa: listar, mudar papel, remover e sair (RF-09, RF-10).

O acesso de quem foi removido acaba na próxima requisição, porque toda ação confere
o vínculo de novo (CA-11). Os dados criados pela pessoa continuam na organização.
"""

from uuid import UUID

from vem_correr.modules.identity.application.invitations import enter_active_organization
from vem_correr.modules.identity.application.ports import (
    AuditLog,
    Clock,
    OrganizationRepository,
    SessionRepository,
    TenantScope,
)
from vem_correr.modules.identity.domain.audit import AuditAction, AuditEvent
from vem_correr.modules.identity.domain.errors import MemberNotFoundError
from vem_correr.modules.identity.domain.organization import (
    Member,
    Role,
    ensure_an_owner_remains,
    ensure_can_manage_members,
    visible_member_roles,
)
from vem_correr.modules.identity.domain.session import Session


class ListMembers:
    def __init__(self, *, organizations: OrganizationRepository, tenant: TenantScope) -> None:
        self._organizations = organizations
        self._tenant = tenant

    def execute(self, *, user_id: UUID, session: Session) -> list[Member]:
        mine = enter_active_organization(self._organizations, self._tenant, user_id, session)
        return self._organizations.list_members(
            mine.organization.id, visible_member_roles(mine.role)
        )


class _ManageMember:
    def __init__(
        self,
        *,
        organizations: OrganizationRepository,
        tenant: TenantScope,
        clock: Clock,
        audit: AuditLog,
    ) -> None:
        self._organizations = organizations
        self._tenant = tenant
        self._clock = clock
        self._audit = audit

    def _target(self, user_id: UUID, session: Session, membership_id: UUID) -> Member:
        mine = enter_active_organization(self._organizations, self._tenant, user_id, session)
        ensure_can_manage_members(mine.role)
        target = self._organizations.get_member(mine.organization.id, membership_id)
        if target is None:
            raise MemberNotFoundError()
        return target

    def _record(self, action: AuditAction, user_id: UUID, session: Session, ip: str | None) -> None:
        self._audit.record(
            AuditEvent(
                action,
                occurred_at=self._clock.now(),
                user_id=user_id,
                organization_id=session.active_organization_id,
                ip=ip,
            )
        )


class ChangeMemberRole(_ManageMember):
    def execute(
        self,
        *,
        user_id: UUID,
        session: Session,
        membership_id: UUID,
        role: Role,
        ip: str | None = None,
    ) -> Member:
        target = self._target(user_id, session, membership_id)
        if target.role is role:
            return target
        ensure_an_owner_remains(
            owners=self._organizations.count_owners(target_org(session)),
            losing_owner=target.role is Role.OWNER,
        )
        self._organizations.change_role(membership_id, role)
        self._record(AuditAction.MEMBER_ROLE_CHANGED, user_id, session, ip)
        changed = self._organizations.get_member(target_org(session), membership_id)
        if changed is None:  # pragma: no cover - acabamos de alterar
            raise MemberNotFoundError()
        return changed


class RemoveMember(_ManageMember):
    def execute(
        self, *, user_id: UUID, session: Session, membership_id: UUID, ip: str | None = None
    ) -> None:
        target = self._target(user_id, session, membership_id)
        ensure_an_owner_remains(
            owners=self._organizations.count_owners(target_org(session)),
            losing_owner=target.role is Role.OWNER,
        )
        self._organizations.remove_member(membership_id)
        self._record(AuditAction.MEMBER_REMOVED, user_id, session, ip)


class LeaveOrganization:
    """Sair da organização ativa (RF-10): o Owner só sai se houver outro Owner (CA-08)."""

    def __init__(
        self,
        *,
        organizations: OrganizationRepository,
        sessions: SessionRepository,
        tenant: TenantScope,
        clock: Clock,
        audit: AuditLog,
    ) -> None:
        self._organizations = organizations
        self._sessions = sessions
        self._tenant = tenant
        self._clock = clock
        self._audit = audit

    def execute(self, *, user_id: UUID, session: Session, ip: str | None = None) -> None:
        mine = enter_active_organization(self._organizations, self._tenant, user_id, session)
        org_id = mine.organization.id
        ensure_an_owner_remains(
            owners=self._organizations.count_owners(org_id),
            losing_owner=mine.role is Role.OWNER,
        )
        own = next(
            m
            for m in self._organizations.list_members(org_id, frozenset(Role))
            if m.user_id == user_id
        )
        self._organizations.remove_member(own.membership_id)
        session.active_organization_id = None
        self._sessions.save(session)
        self._audit.record(
            AuditEvent(
                AuditAction.MEMBER_LEFT,
                occurred_at=self._clock.now(),
                user_id=user_id,
                organization_id=org_id,
                ip=ip,
            )
        )


def target_org(session: Session) -> UUID:
    """A organização ativa, já conferida por enter_active_organization."""
    if session.active_organization_id is None:  # pragma: no cover - conferido antes
        raise MemberNotFoundError()
    return session.active_organization_id
