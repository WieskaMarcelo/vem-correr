"""Casos de uso da recuperação de senha (RF-03, RF-04; CA-03, CA-04, CA-05)."""

from vem_correr.modules.identity.application.ports import (
    AuditLog,
    BreachedPasswordChecker,
    Clock,
    EmailSender,
    LoginAttemptRepository,
    PasswordHasher,
    SessionRepository,
    TokenService,
    UserRepository,
)
from vem_correr.modules.identity.domain.audit import AuditAction, AuditEvent
from vem_correr.modules.identity.domain.errors import (
    BreachedPasswordError,
    InvalidEmailError,
    InvalidPasswordResetTokenError,
)
from vem_correr.modules.identity.domain.password_policy import validate_password
from vem_correr.modules.identity.domain.value_objects import EmailAddress


class RequestPasswordReset:
    def __init__(
        self,
        *,
        users: UserRepository,
        tokens: TokenService,
        email_sender: EmailSender,
        clock: Clock,
        audit: AuditLog,
    ) -> None:
        self._audit = audit
        self._users = users
        self._tokens = tokens
        self._email = email_sender
        self._clock = clock

    def execute(self, raw_email: str, *, ip: str | None = None) -> None:
        """Nunca levanta erro nem diz se o e-mail tem conta (CA-03)."""
        try:
            email = EmailAddress.parse(raw_email)
        except InvalidEmailError:
            return
        user = self._users.get_by_email(email)
        if user is None:
            return
        now = self._clock.now()
        raw_token = self._tokens.generate()
        user.issue_password_reset_token(self._tokens.hash(raw_token), now=now)
        self._users.save(user)
        self._email.send_password_reset(to=user.email, name=user.name.value, raw_token=raw_token)
        self._audit.record(
            AuditEvent(AuditAction.RECOVERY_REQUESTED, occurred_at=now, user_id=user.id, ip=ip)
        )


class ResetPassword:
    def __init__(
        self,
        *,
        users: UserRepository,
        sessions: SessionRepository,
        attempts: LoginAttemptRepository,
        password_hasher: PasswordHasher,
        breached_passwords: BreachedPasswordChecker,
        tokens: TokenService,
        clock: Clock,
        audit: AuditLog,
    ) -> None:
        self._audit = audit
        self._users = users
        self._sessions = sessions
        self._attempts = attempts
        self._hasher = password_hasher
        self._breached = breached_passwords
        self._tokens = tokens
        self._clock = clock

    def execute(self, raw_token: str, new_password: str, *, ip: str | None = None) -> None:
        now = self._clock.now()
        token_hash = self._tokens.hash(raw_token)
        user = self._users.get_by_password_reset_token_hash(token_hash)
        if user is None:
            raise InvalidPasswordResetTokenError()
        # Primeiro o link, depois a senha: quem não tem link válido não consegue usar
        # esta rota para testar senhas contra a lista de vazadas.
        user.ensure_password_reset_token(token_hash, now=now)
        validate_password(new_password)
        if self._breached.is_breached(new_password):
            raise BreachedPasswordError()

        user.reset_password(token_hash, self._hasher.hash(new_password), now=now)
        self._users.save(user)
        # RF-04: trocar a senha encerra as sessões abertas, inclusive de quem a roubou.
        self._sessions.delete_all_for_user(user.id)
        # A pessoa provou controlar o e-mail; o bloqueio por senha errada perde o sentido.
        self._attempts.clear(user.email.value)
        self._audit.record(
            AuditEvent(AuditAction.RECOVERY_COMPLETED, occurred_at=now, user_id=user.id, ip=ip)
        )
