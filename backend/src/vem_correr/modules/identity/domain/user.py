"""Entidade User: a pessoa, com e-mail único na plataforma, fora de qualquer tenant."""

import hmac
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from vem_correr.modules.identity.domain.errors import InvalidVerificationTokenError
from vem_correr.modules.identity.domain.value_objects import Consent, EmailAddress, PersonName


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
            consents=list(consents),
        )

    def verify_email(self, token_hash: str) -> None:
        expected = self.email_verification_token_hash
        # compare_digest compara em tempo constante, evitando ataques de temporização.
        if expected is None or not hmac.compare_digest(expected, token_hash):
            raise InvalidVerificationTokenError()
        self.status = UserStatus.ACTIVE
        self.email_verification_token_hash = None  # uso único

    def __eq__(self, other: object) -> bool:
        return isinstance(other, User) and other.id == self.id

    def __hash__(self) -> int:
        return hash(self.id)
