"""Composition root do módulo de identidade.

É o único lugar que conhece todas as camadas: junta casos de uso, adaptadores e a
transação do banco. Fica fora das camadas de propósito, para que o contrato do
import-linter continue impedindo que a interface dependa da infraestrutura.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, Engine

from vem_correr.modules.identity.application.audit_trail import ListAuditEvents
from vem_correr.modules.identity.application.confirm_email import ConfirmEmail
from vem_correr.modules.identity.application.invitations import (
    AcceptInvitation,
    CancelInvitation,
    InviteMember,
    ListInvitations,
)
from vem_correr.modules.identity.application.members import (
    ChangeMemberRole,
    LeaveOrganization,
    ListMembers,
    RemoveMember,
)
from vem_correr.modules.identity.application.organizations import (
    CreateOrganization,
    ListMyOrganizations,
    SwitchActiveOrganization,
)
from vem_correr.modules.identity.application.password_reset import (
    RequestPasswordReset,
    ResetPassword,
)
from vem_correr.modules.identity.application.ports import (
    BreachedPasswordChecker,
    Clock,
    EmailSender,
    LegalDocumentCatalog,
)
from vem_correr.modules.identity.application.rate_limit import ThrottleRequests
from vem_correr.modules.identity.application.register_user import RegisterUser
from vem_correr.modules.identity.application.resend_verification import ResendVerification
from vem_correr.modules.identity.application.sessions import Authenticate, Login, Logout
from vem_correr.modules.identity.domain.audit import AuditEvent
from vem_correr.modules.identity.domain.user import User
from vem_correr.modules.identity.infrastructure.audit_log import SqlAlchemyAuditLog
from vem_correr.modules.identity.infrastructure.invitation_repository import (
    SqlAlchemyInvitationRepository,
)
from vem_correr.modules.identity.infrastructure.organization_repository import (
    SqlAlchemyOrganizationRepository,
)
from vem_correr.modules.identity.infrastructure.request_log import SqlAlchemyRequestLog
from vem_correr.modules.identity.infrastructure.security import (
    Argon2PasswordHasher,
    SecureTokenService,
)
from vem_correr.modules.identity.infrastructure.session_repository import (
    SqlAlchemyLoginAttempts,
    SqlAlchemySessionRepository,
)
from vem_correr.modules.identity.infrastructure.tenant_context import (
    SqlTenantScope,
    set_tenant_user,
    set_tenant_user_email,
)
from vem_correr.modules.identity.infrastructure.user_repository import (
    SqlAlchemyUserRepository,
)


class _IndependentLoginAttempts:
    """Grava as tentativas de login em transações próprias.

    Uma falha de login termina em exceção, e a exceção desfaz a transação da
    requisição. Se as falhas fossem gravadas nela, seriam desfeitas junto, e o
    bloqueio progressivo (RNF-03) nunca funcionaria.
    """

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def recent_failures(self, account_key: str, since: datetime) -> list[datetime]:
        with self._engine.connect() as conn:
            return SqlAlchemyLoginAttempts(conn).recent_failures(account_key, since)

    def record_failure(self, account_key: str, at: datetime) -> None:
        with self._engine.begin() as conn:
            SqlAlchemyLoginAttempts(conn).record_failure(account_key, at)

    def clear(self, account_key: str) -> None:
        with self._engine.begin() as conn:
            SqlAlchemyLoginAttempts(conn).clear(account_key)


class _IndependentAuditLog:
    """Grava cada evento de auditoria em transação própria.

    Pelo mesmo motivo das tentativas: falha de login e bloqueio terminam em exceção,
    que desfaz a transação da requisição, e a auditoria precisa sobreviver (CA-06).
    Efeito colateral aceito: um evento de sucesso pode ficar gravado mesmo se a
    transação principal falhar logo depois; a auditoria registra a tentativa.
    """

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def record(self, event: AuditEvent) -> None:
        with self._engine.begin() as conn:
            SqlAlchemyAuditLog(conn).record(event)


class SqlIdentityUseCases:
    """Cada caso de uso roda numa transação: confirma se tudo der certo, desfaz se falhar."""

    def __init__(
        self,
        *,
        engine: Engine,
        email_sender: EmailSender,
        breached_passwords: BreachedPasswordChecker,
        legal_documents: LegalDocumentCatalog,
        clock: Clock,
    ) -> None:
        self._engine = engine
        self._email = email_sender
        self._breached = breached_passwords
        self._legal = legal_documents
        self._clock = clock
        self._hasher = Argon2PasswordHasher()
        self._tokens = SecureTokenService()
        self._attempts = _IndependentLoginAttempts(engine)
        self._audit = _IndependentAuditLog(engine)
        self._dummy_hash = self._hasher.hash("senha-ficticia-para-tempo-constante")

    @contextmanager
    def register_user(self) -> Iterator[RegisterUser]:
        with self._engine.begin() as conn:
            yield RegisterUser(
                users=SqlAlchemyUserRepository(conn),
                password_hasher=self._hasher,
                breached_passwords=self._breached,
                tokens=self._tokens,
                email_sender=self._email,
                clock=self._clock,
                legal_documents=self._legal,
            )

    @contextmanager
    def confirm_email(self) -> Iterator[ConfirmEmail]:
        with self._engine.begin() as conn:
            yield ConfirmEmail(
                users=SqlAlchemyUserRepository(conn), tokens=self._tokens, clock=self._clock
            )

    @contextmanager
    def resend_verification(self) -> Iterator[ResendVerification]:
        with self._engine.begin() as conn:
            yield ResendVerification(
                users=SqlAlchemyUserRepository(conn),
                tokens=self._tokens,
                email_sender=self._email,
                clock=self._clock,
            )

    def legal_documents(self) -> LegalDocumentCatalog:
        return self._legal

    @contextmanager
    def login(self) -> Iterator[Login]:
        with self._engine.begin() as conn:
            yield Login(
                users=SqlAlchemyUserRepository(conn),
                sessions=SqlAlchemySessionRepository(conn),
                attempts=self._attempts,
                password_hasher=self._hasher,
                tokens=self._tokens,
                clock=self._clock,
                audit=self._audit,
                dummy_password_hash=self._dummy_hash,
            )

    @contextmanager
    def authenticate(self) -> Iterator[Authenticate]:
        with self._engine.begin() as conn:
            yield Authenticate(
                users=SqlAlchemyUserRepository(conn),
                sessions=SqlAlchemySessionRepository(conn),
                tokens=self._tokens,
                clock=self._clock,
            )

    @contextmanager
    def logout(self) -> Iterator[Logout]:
        with self._engine.begin() as conn:
            yield Logout(sessions=SqlAlchemySessionRepository(conn), tokens=self._tokens)

    @contextmanager
    def request_password_reset(self) -> Iterator[RequestPasswordReset]:
        with self._engine.begin() as conn:
            yield RequestPasswordReset(
                users=SqlAlchemyUserRepository(conn),
                tokens=self._tokens,
                email_sender=self._email,
                clock=self._clock,
                audit=self._audit,
            )

    @contextmanager
    def reset_password(self) -> Iterator[ResetPassword]:
        with self._engine.begin() as conn:
            yield ResetPassword(
                users=SqlAlchemyUserRepository(conn),
                sessions=SqlAlchemySessionRepository(conn),
                attempts=self._attempts,
                password_hasher=self._hasher,
                breached_passwords=self._breached,
                tokens=self._tokens,
                clock=self._clock,
                audit=self._audit,
            )

    @contextmanager
    def throttle(self) -> Iterator[ThrottleRequests]:
        # Transação própria: o pedido conta mesmo que a rota depois termine em erro.
        with self._engine.begin() as conn:
            yield ThrottleRequests(requests=SqlAlchemyRequestLog(conn), clock=self._clock)

    @contextmanager
    def _as_user(self, user_id: UUID) -> Iterator[Connection]:
        """Transação com o contexto da pessoa logada (ADR-0006, SET LOCAL)."""
        with self._engine.begin() as conn:
            set_tenant_user(conn, user_id)
            yield conn

    @contextmanager
    def create_organization(self, user_id: UUID) -> Iterator[CreateOrganization]:
        with self._as_user(user_id) as conn:
            # Auditoria na mesma transação: só fica registrada se a criação valer (CA-07).
            yield CreateOrganization(
                organizations=SqlAlchemyOrganizationRepository(conn),
                sessions=SqlAlchemySessionRepository(conn),
                clock=self._clock,
                audit=SqlAlchemyAuditLog(conn),
            )

    @contextmanager
    def list_my_organizations(self, user_id: UUID) -> Iterator[ListMyOrganizations]:
        with self._as_user(user_id) as conn:
            yield ListMyOrganizations(organizations=SqlAlchemyOrganizationRepository(conn))

    @contextmanager
    def switch_active_organization(self, user_id: UUID) -> Iterator[SwitchActiveOrganization]:
        with self._as_user(user_id) as conn:
            yield SwitchActiveOrganization(
                organizations=SqlAlchemyOrganizationRepository(conn),
                sessions=SqlAlchemySessionRepository(conn),
            )

    @contextmanager
    def _as_person(self, user: User) -> Iterator[Connection]:
        """Como _as_user, e também com o e-mail, para o convidado achar o convite (RF-08)."""
        with self._as_user(user.id) as conn:
            set_tenant_user_email(conn, user.email.value)
            yield conn

    @contextmanager
    def invite_member(self, user: User) -> Iterator[InviteMember]:
        with self._as_user(user.id) as conn:
            yield InviteMember(
                organizations=SqlAlchemyOrganizationRepository(conn),
                invitations=SqlAlchemyInvitationRepository(conn),
                users=SqlAlchemyUserRepository(conn),
                tenant=SqlTenantScope(conn),
                tokens=self._tokens,
                email_sender=self._email,
                clock=self._clock,
                audit=SqlAlchemyAuditLog(conn),
            )

    @contextmanager
    def list_invitations(self, user: User) -> Iterator[ListInvitations]:
        with self._as_user(user.id) as conn:
            yield ListInvitations(
                organizations=SqlAlchemyOrganizationRepository(conn),
                invitations=SqlAlchemyInvitationRepository(conn),
                tenant=SqlTenantScope(conn),
                clock=self._clock,
            )

    @contextmanager
    def cancel_invitation(self, user: User) -> Iterator[CancelInvitation]:
        with self._as_user(user.id) as conn:
            yield CancelInvitation(
                organizations=SqlAlchemyOrganizationRepository(conn),
                invitations=SqlAlchemyInvitationRepository(conn),
                tenant=SqlTenantScope(conn),
                clock=self._clock,
                audit=SqlAlchemyAuditLog(conn),
            )

    @contextmanager
    def accept_invitation(self, user: User) -> Iterator[AcceptInvitation]:
        with self._as_person(user) as conn:
            yield AcceptInvitation(
                organizations=SqlAlchemyOrganizationRepository(conn),
                invitations=SqlAlchemyInvitationRepository(conn),
                sessions=SqlAlchemySessionRepository(conn),
                tenant=SqlTenantScope(conn),
                tokens=self._tokens,
                clock=self._clock,
                audit=SqlAlchemyAuditLog(conn),
            )

    @contextmanager
    def list_audit_events(self, user_id: UUID) -> Iterator[ListAuditEvents]:
        with self._as_user(user_id) as conn:
            yield ListAuditEvents(
                organizations=SqlAlchemyOrganizationRepository(conn),
                tenant=SqlTenantScope(conn),
                trail=SqlAlchemyAuditLog(conn),
            )

    @contextmanager
    def list_members(self, user_id: UUID) -> Iterator[ListMembers]:
        with self._as_user(user_id) as conn:
            yield ListMembers(
                organizations=SqlAlchemyOrganizationRepository(conn), tenant=SqlTenantScope(conn)
            )

    @contextmanager
    def change_member_role(self, user_id: UUID) -> Iterator[ChangeMemberRole]:
        with self._as_user(user_id) as conn:
            yield ChangeMemberRole(
                organizations=SqlAlchemyOrganizationRepository(conn),
                tenant=SqlTenantScope(conn),
                clock=self._clock,
                audit=SqlAlchemyAuditLog(conn),
            )

    @contextmanager
    def remove_member(self, user_id: UUID) -> Iterator[RemoveMember]:
        with self._as_user(user_id) as conn:
            yield RemoveMember(
                organizations=SqlAlchemyOrganizationRepository(conn),
                tenant=SqlTenantScope(conn),
                clock=self._clock,
                audit=SqlAlchemyAuditLog(conn),
            )

    @contextmanager
    def leave_organization(self, user_id: UUID) -> Iterator[LeaveOrganization]:
        with self._as_user(user_id) as conn:
            yield LeaveOrganization(
                organizations=SqlAlchemyOrganizationRepository(conn),
                sessions=SqlAlchemySessionRepository(conn),
                tenant=SqlTenantScope(conn),
                clock=self._clock,
                audit=SqlAlchemyAuditLog(conn),
            )
