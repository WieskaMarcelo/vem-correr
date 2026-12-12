"""Portas: interfaces de que os casos de uso precisam.

O caso de uso depende destas abstrações (Inversão de Dependência, o "D" do SOLID).
A camada de infraestrutura fornece as implementações reais; os testes usam fakes.
"""

from datetime import datetime
from typing import Protocol

from vem_correr.modules.identity.domain.user import User
from vem_correr.modules.identity.domain.value_objects import EmailAddress, LegalDocument


class UserRepository(Protocol):
    def get_by_email(self, email: EmailAddress) -> User | None: ...
    def get_by_verification_token_hash(self, token_hash: str) -> User | None: ...
    def add(self, user: User) -> None:
        """Levanta EmailAlreadyRegisteredError se o e-mail já existir."""
        ...

    def save(self, user: User) -> None: ...


class PasswordHasher(Protocol):
    def hash(self, raw_password: str) -> str: ...


class BreachedPasswordChecker(Protocol):
    def is_breached(self, raw_password: str) -> bool: ...


class TokenService(Protocol):
    def generate(self) -> str: ...
    def hash(self, raw_token: str) -> str: ...


class EmailSender(Protocol):
    def send_verification(self, to: EmailAddress, name: str, raw_token: str) -> None: ...


class Clock(Protocol):
    def now(self) -> datetime: ...


class LegalDocumentCatalog(Protocol):
    def current_version(self, document: LegalDocument) -> str: ...
