"""Caso de uso: reenviar o link de confirmação de e-mail (ADR-0004)."""

from vem_correr.modules.identity.application.ports import (
    Clock,
    EmailSender,
    TokenService,
    UserRepository,
)
from vem_correr.modules.identity.domain.errors import InvalidEmailError
from vem_correr.modules.identity.domain.value_objects import EmailAddress


class ResendVerification:
    def __init__(
        self,
        *,
        users: UserRepository,
        tokens: TokenService,
        email_sender: EmailSender,
        clock: Clock,
    ) -> None:
        self._users = users
        self._tokens = tokens
        self._email = email_sender
        self._clock = clock

    def execute(self, raw_email: str) -> None:
        """Não retorna nada nem levanta erro para e-mail desconhecido ou conta já ativa.

        Assim, a resposta não revela se o e-mail tem conta (mesmo princípio do RF-03).
        """
        try:
            email = EmailAddress.parse(raw_email)
        except InvalidEmailError:
            return
        user = self._users.get_by_email(email)
        if user is None or not user.is_pending_verification:
            return
        raw_token = self._tokens.generate()
        user.issue_verification_token(self._tokens.hash(raw_token), now=self._clock.now())
        self._users.save(user)
        self._email.send_verification(to=email, name=user.name.value, raw_token=raw_token)
