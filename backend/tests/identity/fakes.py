"""Dublês de teste (fakes) para as portas do módulo de identidade.

Fakes são implementações simples e em memória das portas. Eles permitem testar
os casos de uso sem banco, rede ou e-mail de verdade (Clean Architecture: o caso
de uso depende da interface, não da implementação).
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from vem_correr.modules.identity.domain.user import User
from vem_correr.modules.identity.domain.value_objects import EmailAddress, LegalDocument


class InMemoryUserRepository:
    def __init__(self) -> None:
        self.users: dict[UUID, User] = {}

    def get_by_email(self, email: EmailAddress) -> User | None:
        return next((u for u in self.users.values() if u.email == email), None)

    def get_by_verification_token_hash(self, token_hash: str) -> User | None:
        return next(
            (u for u in self.users.values() if u.email_verification_token_hash == token_hash),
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
class FakeEmailSender:
    sent: list[SentVerificationEmail] = field(default_factory=list)

    def send_verification(self, to: EmailAddress, name: str, raw_token: str) -> None:
        self.sent.append(SentVerificationEmail(to=to, name=name, raw_token=raw_token))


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
