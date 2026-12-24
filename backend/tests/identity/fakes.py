"""Dublês de teste (fakes) para as portas do módulo de identidade.

Fakes são implementações simples e em memória das portas. Eles permitem testar
os casos de uso sem banco, rede ou e-mail de verdade (Clean Architecture: o caso
de uso depende da interface, não da implementação).
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from vem_correr.modules.identity.domain.audit import AuditAction, AuditEntry, AuditEvent
from vem_correr.modules.identity.domain.invitation import Invitation
from vem_correr.modules.identity.domain.organization import (
    Member,
    Membership,
    MyOrganization,
    Organization,
    Role,
)
from vem_correr.modules.identity.domain.session import Session
from vem_correr.modules.identity.domain.user import User
from vem_correr.modules.identity.domain.value_objects import (
    EmailAddress,
    LegalDocument,
    PersonName,
)


class InMemoryUserRepository:
    def __init__(self) -> None:
        self.users: dict[UUID, User] = {}

    def get_by_email(self, email: EmailAddress) -> User | None:
        return next((u for u in self.users.values() if u.email == email), None)

    def get_by_id(self, user_id: UUID) -> User | None:
        return self.users.get(user_id)

    def get_by_verification_token_hash(self, token_hash: str) -> User | None:
        return next(
            (u for u in self.users.values() if u.email_verification_token_hash == token_hash),
            None,
        )

    def get_by_password_reset_token_hash(self, token_hash: str) -> User | None:
        return next(
            (u for u in self.users.values() if u.password_reset_token_hash == token_hash),
            None,
        )

    def add(self, user: User) -> None:
        self.users[user.id] = user

    def save(self, user: User) -> None:
        self.users[user.id] = user


class FakePasswordHasher:
    """Hash falso e determinístico: suficiente para provar que a senha pura não é guardada."""

    calls: int

    def __init__(self) -> None:
        self.calls = 0

    def hash(self, raw_password: str) -> str:
        self.calls += 1
        return f"hashed::{len(raw_password)}::{raw_password[::-1]}"

    def verify(self, password_hash: str, raw_password: str) -> bool:
        self.calls += 1
        return password_hash == f"hashed::{len(raw_password)}::{raw_password[::-1]}"


class FakeBreachedPasswordChecker:
    def __init__(self, breached: set[str] | None = None) -> None:
        self.breached = breached or set()

    def is_breached(self, raw_password: str) -> bool:
        return raw_password in self.breached


class FakeTokenService:
    def __init__(self) -> None:
        self.counter = 0

    def generate(self) -> str:
        self.counter += 1
        return f"raw-token-{self.counter}"

    def hash(self, raw_token: str) -> str:
        return f"sha::{raw_token}"


@dataclass
class SentVerificationEmail:
    to: EmailAddress
    name: str
    raw_token: str


@dataclass
class SentInvitationEmail:
    to: EmailAddress
    organization_name: str
    inviter_name: str
    raw_token: str


@dataclass
class FakeEmailSender:
    sent: list[SentVerificationEmail] = field(default_factory=list)
    password_resets: list[SentVerificationEmail] = field(default_factory=list)
    invitations: list[SentInvitationEmail] = field(default_factory=list)

    def send_verification(self, to: EmailAddress, name: str, raw_token: str) -> None:
        self.sent.append(SentVerificationEmail(to=to, name=name, raw_token=raw_token))

    def send_password_reset(self, to: EmailAddress, name: str, raw_token: str) -> None:
        self.password_resets.append(SentVerificationEmail(to=to, name=name, raw_token=raw_token))

    def send_invitation(
        self, to: EmailAddress, *, organization_name: str, inviter_name: str, raw_token: str
    ) -> None:
        self.invitations.append(SentInvitationEmail(to, organization_name, inviter_name, raw_token))


class FixedClock:
    def __init__(self, now: datetime | None = None) -> None:
        self._now = now or datetime(2026, 12, 12, 12, 0, tzinfo=UTC)

    def now(self) -> datetime:
        return self._now


class FakeLegalDocuments:
    def __init__(self, versions: dict[LegalDocument, str] | None = None) -> None:
        self.versions = versions or {
            LegalDocument.TERMS_OF_USE: "2026-12-01",
            LegalDocument.PRIVACY_POLICY: "2026-12-01",
        }

    def current_version(self, document: LegalDocument) -> str:
        return self.versions[document]


class InMemorySessionRepository:
    def __init__(self) -> None:
        self.sessions: dict[str, Session] = {}

    def add(self, session: Session) -> None:
        self.sessions[session.token_hash] = session

    def get_by_token_hash(self, token_hash: str) -> Session | None:
        return self.sessions.get(token_hash)

    def save(self, session: Session) -> None:
        self.sessions[session.token_hash] = session

    def delete(self, session: Session) -> None:
        self.sessions.pop(session.token_hash, None)

    def delete_all_for_user(self, user_id: UUID) -> None:
        self.sessions = {k: s for k, s in self.sessions.items() if s.user_id != user_id}


class InMemoryLoginAttempts:
    def __init__(self) -> None:
        self.failures: dict[str, list[datetime]] = {}

    def recent_failures(self, account_key: str, since: datetime) -> list[datetime]:
        return [f for f in self.failures.get(account_key, []) if f >= since]

    def record_failure(self, account_key: str, at: datetime) -> None:
        self.failures.setdefault(account_key, []).append(at)

    def clear(self, account_key: str) -> None:
        self.failures.pop(account_key, None)


class InMemoryAuditLog:
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []
        # Nome por pessoa, para a leitura do log (AuditTrail).
        self.names: dict[UUID, str] = {}

    def record(self, event: AuditEvent) -> None:
        self.events.append(event)

    def actions(self) -> list[AuditAction]:
        return [e.action for e in self.events]

    def recent(self, organization_id: UUID, *, limit: int) -> list[AuditEntry]:
        da_org = [e for e in self.events if e.organization_id == organization_id]
        da_org.sort(key=lambda e: e.occurred_at, reverse=True)
        return [
            AuditEntry(
                e.id,
                e.action,
                e.occurred_at,
                self.names.get(e.user_id) if e.user_id else None,
            )
            for e in da_org[:limit]
        ]


class InMemoryRequestLog:
    def __init__(self) -> None:
        self.hits: dict[tuple[str, str], list[datetime]] = {}

    def recent(self, bucket: str, key: str, since: datetime) -> list[datetime]:
        return sorted(h for h in self.hits.get((bucket, key), []) if h > since)

    def add(self, bucket: str, key: str, at: datetime, *, prune_before: datetime) -> None:
        kept = [h for h in self.hits.get((bucket, key), []) if h > prune_before]
        self.hits[(bucket, key)] = [*kept, at]


class InMemoryOrganizationRepository:
    """Guarda organizações e vínculos; consulta sempre a partir do usuário (RF-11)."""

    def __init__(self) -> None:
        self.organizations: dict[UUID, Organization] = {}
        self.memberships: list[Membership] = []
        # Nome e e-mail por pessoa, para a lista de membros.
        self.people: dict[UUID, tuple[str, str]] = {}

    def add(self, organization: Organization, owner: Membership) -> None:
        self.organizations[organization.id] = organization
        self.memberships.append(owner)

    def add_member(self, membership: Membership) -> None:
        self.memberships.append(membership)

    def list_for_user(self, user_id: UUID) -> list[MyOrganization]:
        return [
            MyOrganization(self.organizations[m.organization_id], m.role)
            for m in self.memberships
            if m.user_id == user_id
        ]

    def get_for_member(self, organization_id: UUID, user_id: UUID) -> MyOrganization | None:
        return next(
            (o for o in self.list_for_user(user_id) if o.organization.id == organization_id),
            None,
        )

    def list_members(self, organization_id: UUID, roles: frozenset[Role]) -> list[Member]:
        found = []
        for m in self.memberships:
            if m.organization_id == organization_id and m.role in roles:
                name, email = self.people.get(
                    m.user_id, ("Pessoa Teste", f"{m.user_id.hex[:8]}@exemplo.com")
                )
                found.append(
                    Member(
                        m.id, m.user_id, PersonName(name), EmailAddress(email), m.role, m.created_at
                    )
                )
        return sorted(found, key=lambda x: x.name.value)

    def get_member(self, organization_id: UUID, membership_id: UUID) -> Member | None:
        return next(
            (
                m
                for m in self.list_members(organization_id, frozenset(Role))
                if m.membership_id == membership_id
            ),
            None,
        )

    def count_owners(self, organization_id: UUID) -> int:
        return sum(
            1
            for m in self.memberships
            if m.organization_id == organization_id and m.role is Role.OWNER
        )

    def change_role(self, membership_id: UUID, role: Role) -> None:
        self.memberships = [
            Membership(m.id, m.organization_id, m.user_id, role, m.created_at)
            if m.id == membership_id
            else m
            for m in self.memberships
        ]

    def remove_member(self, membership_id: UUID) -> None:
        self.memberships = [m for m in self.memberships if m.id != membership_id]


class RecordingTenantScope:
    """Registra em quais organizações o caso de uso entrou (ADR-0006)."""

    def __init__(self) -> None:
        self.entered: list[UUID] = []

    def enter(self, organization_id: UUID) -> None:
        self.entered.append(organization_id)


class InMemoryInvitationRepository:
    def __init__(self) -> None:
        self.invitations: dict[UUID, Invitation] = {}

    def add(self, invitation: Invitation) -> None:
        self.invitations[invitation.id] = invitation

    def save(self, invitation: Invitation) -> None:
        self.invitations[invitation.id] = invitation

    def get(self, organization_id: UUID, invitation_id: UUID) -> Invitation | None:
        found = self.invitations.get(invitation_id)
        return found if found and found.organization_id == organization_id else None

    def get_by_token_hash(self, token_hash: str) -> Invitation | None:
        return next((i for i in self.invitations.values() if i.token_hash == token_hash), None)

    def pending_for_email(self, organization_id: UUID, email: EmailAddress) -> Invitation | None:
        return next(
            (
                i
                for i in self.invitations.values()
                if i.organization_id == organization_id and i.email == email and i.is_pending
            ),
            None,
        )

    def list_pending(
        self, organization_id: UUID, roles: frozenset[Role], now: datetime
    ) -> list[Invitation]:
        return sorted(
            (
                i
                for i in self.invitations.values()
                if i.organization_id == organization_id
                and i.is_pending
                and i.role in roles
                and not i.is_expired(now)
            ),
            key=lambda i: i.created_at,
        )
