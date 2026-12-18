"""Casos de uso de convites: convidar, listar, cancelar e aceitar (RF-08, RF-10, RF-15).

Convidar, listar e cancelar acontecem na organização ativa da sessão, conferida
contra o vínculo a cada requisição (RF-09: quem perdeu o vínculo perde o acesso na hora).
"""

from uuid import UUID

from vem_correr.modules.identity.application.ports import (
    AuditLog,
    Clock,
    EmailSender,
    InvitationRepository,
    OrganizationRepository,
    SessionRepository,
    TenantScope,
    TokenService,
    UserRepository,
)
from vem_correr.modules.identity.domain.audit import AuditAction, AuditEvent
from vem_correr.modules.identity.domain.errors import (
    AlreadyMemberError,
    InvalidInvitationTokenError,
    InvitationNotFoundError,
    NoActiveOrganizationError,
)
from vem_correr.modules.identity.domain.invitation import (
    Invitation,
    ensure_can_manage_invitation,
    visible_roles,
)
from vem_correr.modules.identity.domain.organization import MyOrganization, Role
from vem_correr.modules.identity.domain.session import Session
from vem_correr.modules.identity.domain.user import User
from vem_correr.modules.identity.domain.value_objects import EmailAddress


def enter_active_organization(
    organizations: OrganizationRepository, tenant: TenantScope, user_id: UUID, session: Session
) -> MyOrganization:
    """Confere o vínculo com a organização ativa e só então entra no contexto dela."""
    if session.active_organization_id is None:
        raise NoActiveOrganizationError()
    mine = organizations.get_for_member(session.active_organization_id, user_id)
    if mine is None:
        raise NoActiveOrganizationError()
    tenant.enter(mine.organization.id)
    return mine


class InviteMember:
    def __init__(
        self,
        *,
        organizations: OrganizationRepository,
        invitations: InvitationRepository,
        users: UserRepository,
        tenant: TenantScope,
        tokens: TokenService,
        email_sender: EmailSender,
        clock: Clock,
        audit: AuditLog,
    ) -> None:
        self._organizations = organizations
        self._invitations = invitations
        self._users = users
        self._tenant = tenant
        self._tokens = tokens
        self._email = email_sender
        self._clock = clock
        self._audit = audit

    def execute(
        self, *, actor: User, session: Session, email: str, role: Role, ip: str | None = None
    ) -> Invitation:
        now = self._clock.now()
        address = EmailAddress.parse(email)
        mine = enter_active_organization(self._organizations, self._tenant, actor.id, session)
        ensure_can_manage_invitation(mine.role, role)  # CA-10
        org_id = mine.organization.id

        invited_user = self._users.get_by_email(address)
        if invited_user and self._organizations.get_for_member(org_id, invited_user.id):
            raise AlreadyMemberError()

        # Convidar de novo o mesmo e-mail cancela o link anterior (regra de 2026-12-18).
        previous = self._invitations.pending_for_email(org_id, address)
        if previous is not None:
            previous.cancel(now)
            self._invitations.save(previous)

        raw_token = self._tokens.generate()
        invitation = Invitation.issue(
            organization_id=org_id,
            email=address,
            role=role,
            token_hash=self._tokens.hash(raw_token),
            invited_by=actor.id,
            now=now,
        )
        self._invitations.add(invitation)
        self._email.send_invitation(
            address,
            organization_name=mine.organization.name.value,
            inviter_name=actor.name.value,
            raw_token=raw_token,
        )
        self._audit.record(
            AuditEvent(
                AuditAction.INVITATION_CREATED,
                occurred_at=now,
                user_id=actor.id,
                organization_id=org_id,
                ip=ip,
            )
        )
        return invitation


class ListInvitations:
    """Convites pendentes e dentro do prazo, filtrados pelo papel de quem vê (RF-10)."""

    def __init__(
        self,
        *,
        organizations: OrganizationRepository,
        invitations: InvitationRepository,
        tenant: TenantScope,
        clock: Clock,
    ) -> None:
        self._organizations = organizations
        self._invitations = invitations
        self._tenant = tenant
        self._clock = clock

    def execute(self, *, user_id: UUID, session: Session) -> list[Invitation]:
        mine = enter_active_organization(self._organizations, self._tenant, user_id, session)
        return self._invitations.list_pending(
            mine.organization.id, visible_roles(mine.role), self._clock.now()
        )


class CancelInvitation:
    def __init__(
        self,
        *,
        organizations: OrganizationRepository,
        invitations: InvitationRepository,
        tenant: TenantScope,
        clock: Clock,
        audit: AuditLog,
    ) -> None:
        self._organizations = organizations
        self._invitations = invitations
        self._tenant = tenant
        self._clock = clock
        self._audit = audit

    def execute(
        self, *, user_id: UUID, session: Session, invitation_id: UUID, ip: str | None = None
    ) -> None:
        now = self._clock.now()
        mine = enter_active_organization(self._organizations, self._tenant, user_id, session)
        invitation = self._invitations.get(mine.organization.id, invitation_id)
        if invitation is None or not invitation.is_pending:
            raise InvitationNotFoundError()
        ensure_can_manage_invitation(mine.role, invitation.role)
        invitation.cancel(now)
        self._invitations.save(invitation)
        self._audit.record(
            AuditEvent(
                AuditAction.INVITATION_CANCELLED,
                occurred_at=now,
                user_id=user_id,
                organization_id=mine.organization.id,
                ip=ip,
            )
        )


class AcceptInvitation:
    """Quem entrou com a conta do e-mail convidado aceita e vira membro (RF-08)."""

    def __init__(
        self,
        *,
        organizations: OrganizationRepository,
        invitations: InvitationRepository,
        sessions: SessionRepository,
        tenant: TenantScope,
        tokens: TokenService,
        clock: Clock,
        audit: AuditLog,
    ) -> None:
        self._organizations = organizations
        self._invitations = invitations
        self._sessions = sessions
        self._tenant = tenant
        self._tokens = tokens
        self._clock = clock
        self._audit = audit

    def execute(
        self, *, user: User, session: Session, raw_token: str, ip: str | None = None
    ) -> MyOrganization:
        now = self._clock.now()
        invitation = self._invitations.get_by_token_hash(self._tokens.hash(raw_token))
        if invitation is None:
            raise InvalidInvitationTokenError()
        if self._organizations.get_for_member(invitation.organization_id, user.id):
            raise AlreadyMemberError()
        membership = invitation.accept(user_id=user.id, email=user.email, now=now)
        # O convite válido é a autorização para entrar no contexto da organização.
        self._tenant.enter(invitation.organization_id)
        self._invitations.save(invitation)
        self._organizations.add_member(membership)
        session.active_organization_id = invitation.organization_id
        self._sessions.save(session)
        self._audit.record(
            AuditEvent(
                AuditAction.INVITATION_ACCEPTED,
                occurred_at=now,
                user_id=user.id,
                organization_id=invitation.organization_id,
                ip=ip,
            )
        )
        mine = self._organizations.get_for_member(invitation.organization_id, user.id)
        if mine is None:  # pragma: no cover - o vínculo acabou de ser criado
            raise InvalidInvitationTokenError()
        return mine
