"""Casos de uso de sessão: Login, Authenticate e Logout (RF-02, RNF-02, RNF-03)."""

import math
from dataclasses import dataclass

from vem_correr.modules.identity.application.ports import (
    AuditLog,
    Clock,
    LoginAttemptRepository,
    PasswordHasher,
    SessionRepository,
    TokenService,
    UserRepository,
)
from vem_correr.modules.identity.domain.audit import AuditAction, AuditEvent
from vem_correr.modules.identity.domain.errors import (
    EmailNotVerifiedError,
    InvalidCredentialsError,
    InvalidEmailError,
    NotAuthenticatedError,
    TooManyLoginAttemptsError,
)
from vem_correr.modules.identity.domain.login_throttle import FAILURE_WINDOW, locked_until
from vem_correr.modules.identity.domain.session import Session
from vem_correr.modules.identity.domain.user import User, UserStatus
from vem_correr.modules.identity.domain.value_objects import EmailAddress


@dataclass(frozen=True, slots=True)
class LoginResult:
    raw_session_token: str
    user: User


class Login:
    def __init__(
        self,
        *,
        users: UserRepository,
        sessions: SessionRepository,
        attempts: LoginAttemptRepository,
        password_hasher: PasswordHasher,
        tokens: TokenService,
        clock: Clock,
        audit: AuditLog,
        dummy_password_hash: str,
    ) -> None:
        self._audit = audit
        self._users = users
        self._sessions = sessions
        self._attempts = attempts
        self._hasher = password_hasher
        self._tokens = tokens
        self._clock = clock
        # Hash fictício: quando o e-mail não existe, verificamos a senha contra ele para
        # que o tempo de resposta seja parecido com o de uma conta real.
        self._dummy_hash = dummy_password_hash

    def execute(self, raw_email: str, raw_password: str, *, ip: str | None = None) -> LoginResult:
        now = self._clock.now()
        account_key = raw_email.strip().lower()
        user = self._find_user(raw_email)

        def audit(action: AuditAction) -> None:
            self._audit.record(
                AuditEvent(action, occurred_at=now, user_id=user.id if user else None, ip=ip)
            )

        until = locked_until(
            self._attempts.recent_failures(account_key, since=now - FAILURE_WINDOW), now=now
        )
        if until is not None:
            audit(AuditAction.LOGIN_BLOCKED)  # CA-06
            raise TooManyLoginAttemptsError(math.ceil((until - now).total_seconds()))

        password_ok = self._hasher.verify(
            user.password_hash if user else self._dummy_hash, raw_password
        )
        if user is None or not password_ok:
            self._attempts.record_failure(account_key, at=now)
            audit(AuditAction.LOGIN_FAILED)
            raise InvalidCredentialsError()

        # A pendência só é revelada a quem acertou a senha.
        if user.status is not UserStatus.ACTIVE:
            raise EmailNotVerifiedError()

        self._attempts.clear(account_key)
        raw_token = self._tokens.generate()
        self._sessions.add(
            Session.open(user_id=user.id, token_hash=self._tokens.hash(raw_token), now=now)
        )
        audit(AuditAction.LOGIN_SUCCEEDED)
        return LoginResult(raw_session_token=raw_token, user=user)

    def _find_user(self, raw_email: str) -> User | None:
        try:
            return self._users.get_by_email(EmailAddress.parse(raw_email))
        except InvalidEmailError:
            return None


@dataclass(frozen=True, slots=True)
class Authenticated:
    user: User
    session: Session


class Authenticate:
    """Resolve o cookie de sessão em um usuário ativo, a cada requisição (ADR-0003)."""

    def __init__(
        self,
        *,
        users: UserRepository,
        sessions: SessionRepository,
        tokens: TokenService,
        clock: Clock,
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._tokens = tokens
        self._clock = clock

    def execute(self, raw_session_token: str) -> Authenticated:
        now = self._clock.now()
        session = self._sessions.get_by_token_hash(self._tokens.hash(raw_session_token))
        if session is None:
            raise NotAuthenticatedError()
        if session.is_expired(now):
            self._sessions.delete(session)
            raise NotAuthenticatedError()
        user = self._users.get_by_id(session.user_id)
        if user is None or user.status is not UserStatus.ACTIVE:
            self._sessions.delete(session)
            raise NotAuthenticatedError()
        session.touch(now)
        self._sessions.save(session)
        return Authenticated(user=user, session=session)


class Logout:
    """Apaga a sessão no servidor. Repetir o logout não é erro (operação idempotente)."""

    def __init__(self, *, sessions: SessionRepository, tokens: TokenService) -> None:
        self._sessions = sessions
        self._tokens = tokens

    def execute(self, raw_session_token: str) -> None:
        session = self._sessions.get_by_token_hash(self._tokens.hash(raw_session_token))
        if session is not None:
            self._sessions.delete(session)
