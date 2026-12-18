"""Composition root do módulo de identidade.

É o único lugar que conhece todas as camadas: junta casos de uso, adaptadores e a
transação do banco. Fica fora das camadas de propósito, para que o contrato do
import-linter continue impedindo que a interface dependa da infraestrutura.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import Engine

from vem_correr.modules.identity.application.confirm_email import ConfirmEmail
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
from vem_correr.modules.identity.application.register_user import RegisterUser
from vem_correr.modules.identity.application.resend_verification import ResendVerification
from vem_correr.modules.identity.application.sessions import Authenticate, Login, Logout
from vem_correr.modules.identity.infrastructure.security import (
    Argon2PasswordHasher,
    SecureTokenService,
)
from vem_correr.modules.identity.infrastructure.session_repository import (
    SqlAlchemyLoginAttempts,
    SqlAlchemySessionRepository,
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
            )
