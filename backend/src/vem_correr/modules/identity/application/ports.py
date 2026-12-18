"""Portas: interfaces de que os casos de uso precisam.

O caso de uso depende destas abstrações (Inversão de Dependência, o "D" do SOLID).
A camada de infraestrutura fornece as implementações reais; os testes usam fakes.
"""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from vem_correr.modules.identity.domain.audit import AuditEvent
from vem_correr.modules.identity.domain.invitation import Invitation
from vem_correr.modules.identity.domain.organization import (
    Membership,
    MyOrganization,
    Organization,
    Role,
)
from vem_correr.modules.identity.domain.session import Session
from vem_correr.modules.identity.domain.user import User
from vem_correr.modules.identity.domain.value_objects import EmailAddress, LegalDocument


class UserRepository(Protocol):
    def get_by_email(self, email: EmailAddress) -> User | None: ...
    def get_by_id(self, user_id: UUID) -> User | None: ...
    def get_by_verification_token_hash(self, token_hash: str) -> User | None: ...
    def get_by_password_reset_token_hash(self, token_hash: str) -> User | None: ...
    def add(self, user: User) -> None:
        """Levanta EmailAlreadyRegisteredError se o e-mail já existir."""
        ...

    def save(self, user: User) -> None: ...


class PasswordHasher(Protocol):
    def hash(self, raw_password: str) -> str: ...
    def verify(self, password_hash: str, raw_password: str) -> bool: ...


class BreachedPasswordChecker(Protocol):
    def is_breached(self, raw_password: str) -> bool: ...


class TokenService(Protocol):
    def generate(self) -> str: ...
    def hash(self, raw_token: str) -> str: ...


class EmailSender(Protocol):
    def send_verification(self, to: EmailAddress, name: str, raw_token: str) -> None: ...
    def send_password_reset(self, to: EmailAddress, name: str, raw_token: str) -> None: ...
    def send_invitation(
        self, to: EmailAddress, *, organization_name: str, inviter_name: str, raw_token: str
    ) -> None: ...


class Clock(Protocol):
    def now(self) -> datetime: ...


class LegalDocumentCatalog(Protocol):
    def current_version(self, document: LegalDocument) -> str: ...


class SessionRepository(Protocol):
    def add(self, session: Session) -> None: ...
    def get_by_token_hash(self, token_hash: str) -> Session | None: ...
    def save(self, session: Session) -> None: ...
    def delete(self, session: Session) -> None: ...
    def delete_all_for_user(self, user_id: UUID) -> None: ...


class LoginAttemptRepository(Protocol):
    """Falhas de login por conta (e-mail normalizado), existindo a conta ou não."""

    def recent_failures(self, account_key: str, since: datetime) -> list[datetime]: ...
    def record_failure(self, account_key: str, at: datetime) -> None: ...
    def clear(self, account_key: str) -> None: ...


class AuditLog(Protocol):
    """Registro só de inclusão: eventos nunca são alterados nem apagados pela aplicação."""

    def record(self, event: AuditEvent) -> None: ...


class RequestLog(Protocol):
    """Pedidos aceitos por grupo de rotas e origem (IP), para o limite do RNF-03.

    `recent` devolve os pedidos estritamente depois de `since`, em ordem.
    """

    def recent(self, bucket: str, key: str, since: datetime) -> list[datetime]: ...
    def add(self, bucket: str, key: str, at: datetime, *, prune_before: datetime) -> None: ...


class OrganizationRepository(Protocol):
    """Organizações e vínculos (RF-06, RF-07). Toda consulta parte de quem pergunta,
    para que ninguém enxergue organizações em que não tem vínculo (RF-11)."""

    def add(self, organization: Organization, owner: Membership) -> None: ...
    def add_member(self, membership: Membership) -> None: ...
    def list_for_user(self, user_id: UUID) -> list[MyOrganization]: ...
    def get_for_member(self, organization_id: UUID, user_id: UUID) -> MyOrganization | None: ...


class TenantScope(Protocol):
    """Entra no contexto de uma organização na transação atual (ADR-0006).

    O caso de uso só chama depois de conferir o vínculo ou o convite: é a aplicação
    que decide, e o banco passa a filtrar por essa organização dali em diante.
    """

    def enter(self, organization_id: UUID) -> None: ...


class InvitationRepository(Protocol):
    """Convites (RF-08). Fora de `get_by_token_hash`, tudo dentro da organização ativa."""

    def add(self, invitation: Invitation) -> None: ...
    def save(self, invitation: Invitation) -> None: ...
    def get(self, organization_id: UUID, invitation_id: UUID) -> Invitation | None: ...
    def get_by_token_hash(self, token_hash: str) -> Invitation | None: ...
    def pending_for_email(
        self, organization_id: UUID, email: EmailAddress
    ) -> Invitation | None: ...
    def list_pending(
        self, organization_id: UUID, roles: frozenset[Role], now: datetime
    ) -> list[Invitation]: ...
