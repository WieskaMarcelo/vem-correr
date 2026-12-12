"""Composition root do módulo de identidade.

É o único lugar que conhece todas as camadas: junta casos de uso, adaptadores e a
transação do banco. Fica fora das camadas de propósito, para que o contrato do
import-linter continue impedindo que a interface dependa da infraestrutura.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine

from vem_correr.modules.identity.application.confirm_email import ConfirmEmail
from vem_correr.modules.identity.application.ports import (
    BreachedPasswordChecker,
    Clock,
    EmailSender,
    LegalDocumentCatalog,
)
from vem_correr.modules.identity.application.register_user import RegisterUser
from vem_correr.modules.identity.application.resend_verification import ResendVerification
from vem_correr.modules.identity.infrastructure.security import (
    Argon2PasswordHasher,
    SecureTokenService,
)
from vem_correr.modules.identity.infrastructure.user_repository import (
    SqlAlchemyUserRepository,
)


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
