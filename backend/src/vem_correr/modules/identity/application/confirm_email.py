"""Caso de uso: confirmar e-mail e ativar a conta (RF-01)."""

from vem_correr.modules.identity.application.ports import Clock, TokenService, UserRepository
from vem_correr.modules.identity.domain.errors import InvalidVerificationTokenError


class ConfirmEmail:
    def __init__(self, *, users: UserRepository, tokens: TokenService, clock: Clock) -> None:
        self._users = users
        self._tokens = tokens
        self._clock = clock

    def execute(self, raw_token: str) -> None:
        token_hash = self._tokens.hash(raw_token)
        user = self._users.get_by_verification_token_hash(token_hash)
        if user is None:
            raise InvalidVerificationTokenError()
        user.verify_email(token_hash, now=self._clock.now())
        self._users.save(user)
