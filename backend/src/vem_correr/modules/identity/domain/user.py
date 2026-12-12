"""Entidade User: a pessoa, com e-mail único na plataforma, fora de qualquer tenant."""

import hmac
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID, uuid4

from vem_correr.modules.identity.domain.errors import (
    ExpiredVerificationTokenError,
    InvalidVerificationTokenError,
)
from vem_correr.modules.identity.domain.value_objects import Consent, EmailAddress, PersonName

# ADR-0004: o link de confirmação vale 24 horas e pode ser reenviado.
VERIFICATION_TOKEN_TTL = timedelta(hours=24)


class UserStatus(StrEnum):
    PENDING_VERIFICATION = "pending_verification"
    ACTIVE = "active"


@dataclass(eq=False, slots=True)
class User:
    """Entidades são comparadas pela identidade (id), não pelo conteúdo."""

    id: UUID
    name: PersonName
    email: EmailAddress
    password_hash: str
    status: UserStatus
    created_at: datetime
    email_verification_token_hash: str | None
    email_verification_expires_at: datetime | None
    consents: list[Consent] = field(default_factory=list)

    @classmethod
    def register(
        cls,
        *,
        name: PersonName,
        email: EmailAddress,
        password_hash: str,
        verification_token_hash: str,
        consents: list[Consent],
        now: datetime,
    ) -> "User":
        return cls(
            id=uuid4(),
            name=name,
            email=email,
            password_hash=password_hash,
            status=UserStatus.PENDING_VERIFICATION,
            created_at=now,
            email_verification_token_hash=verification_token_hash,
            email_verification_expires_at=now + VERIFICATION_TOKEN_TTL,
            consents=list(consents),
        )

    @property
    def is_pending_verification(self) -> bool:
        return self.status is UserStatus.PENDING_VERIFICATION

    def issue_verification_token(self, token_hash: str, *, now: datetime) -> None:
        """Gera um novo link: o anterior deixa de valer e a validade recomeça."""
        self.email_verification_token_hash = token_hash
        self.email_verification_expires_at = now + VERIFICATION_TOKEN_TTL

    def verify_email(self, token_hash: str, *, now: datetime) -> None:
        expected = self.email_verification_token_hash
        # compare_digest compara em tempo constante, evitando ataques de temporização.
        if expected is None or not hmac.compare_digest(expected, token_hash):
            raise InvalidVerificationTokenError()
        if self.email_verification_expires_at is None or now > self.email_verification_expires_at:
            raise ExpiredVerificationTokenError()
        self.status = UserStatus.ACTIVE
        self.email_verification_token_hash = None  # uso único
        self.email_verification_expires_at = None

    def __eq__(self, other: object) -> bool:
        return isinstance(other, User) and other.id == self.id

    def __hash__(self) -> int:
        return hash(self.id)
